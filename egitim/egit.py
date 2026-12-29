"""Kai on egitimi. Duzenli kayit alir, tekrar calistirinca kaldigi yerden devam eder.
Kullanim:  python egit.py
Durdurmak: Ctrl+C (kaydedip cikar)
"""
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
from tokenizers import Tokenizer

from model import AYARLAR, Kai

BOYUT = sys.argv[1] if len(sys.argv) > 1 else "100m"   # python egit.py 300m
MIKRO = 8                             # bellek yetmezse 4 yap
BIRIKTIR = 128 // MIKRO               # toplam batch 128
AZAMI_SICAKLIK = 83
TUR = 1            # verinin uzerinden kac kez gecilecek
TEPE_LR = 6e-4
ISINMA = 500       # guncelleme sayisi
KAYIT_ARALIGI = 200
OLCUM_ARALIGI = 500

KOK = Path(__file__).parent.parent
KAYIT = KOK / "kayit" / ("son.pt" if BOYUT == "100m" else f"son-{BOYUT}.pt")


def sicaklik():
    try:
        return int(subprocess.check_output(
            ["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"],
            timeout=10).split()[0])
    except Exception:
        return 0


def yukle(ad):
    return np.fromfile(KOK / "veri" / f"{ad}.bin", dtype=np.uint16)


def ornek_al(veri, uzunluk):
    bas = torch.randint(len(veri) - uzunluk - 1, (MIKRO,)).tolist()
    x = np.stack([veri[i:i + uzunluk + 1] for i in bas]).astype(np.int64)
    x = torch.from_numpy(x).pin_memory().cuda(non_blocking=True)
    return x[:, :-1], x[:, 1:]


def lr_hesapla(adim, toplam):
    if adim < ISINMA:
        return TEPE_LR * (adim + 1) / ISINMA
    oran = min(1.0, (adim - ISINMA) / max(1, toplam - ISINMA))
    return TEPE_LR * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * oran)))


@torch.no_grad()
def olc(model, veri):
    model.eval()
    kayiplar = []
    for _ in range(25):
        x, y = ornek_al(veri, model.a.baglam)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            kayiplar.append(model(x, y)[1].item())
    model.train()
    return sum(kayiplar) / len(kayiplar)


@torch.no_grad()
def yaz(model, tok, giris="Türkiye'nin en güzel şehri"):
    model.eval()
    idx = torch.tensor([tok.encode(giris).ids], device="cuda")
    for _ in range(60):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logit, _ = model(idx)
        degerler, sira = torch.topk(logit[0, -1].float() / 0.8, 50)
        yeni = sira[torch.multinomial(degerler.softmax(-1), 1)]
        idx = torch.cat((idx, yeni[None]), dim=1)
    model.train()
    return tok.decode(idx[0].tolist())


def kaydet(model, opt, adim):
    KAYIT.parent.mkdir(exist_ok=True)
    gecici = KAYIT.with_suffix(".tmp")
    torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "adim": adim}, gecici)
    os.replace(gecici, KAYIT)  # elektrik kesilirse eski kayit bozulmaz


def main():
    torch.manual_seed(int(time.time()))
    torch.set_float32_matmul_precision("high")
    tok = Tokenizer.from_file(str(KOK / "tokenizer.json"))
    egitim, dogrulama = yukle("egitim"), yukle("dogrulama")

    model = Kai(AYARLAR[BOYUT]).cuda().train()
    baglam = model.a.baglam
    agirlikli = [p for p in model.parameters() if p.dim() >= 2]
    digerleri = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW(
        [{"params": agirlikli, "weight_decay": 0.1}, {"params": digerleri, "weight_decay": 0.0}],
        lr=TEPE_LR, betas=(0.9, 0.95), fused=True)

    # derlenen surum ayni agirliklari kullanir, yalniz egitim adiminda
    ileri = torch.compile(model) if "derle" in sys.argv else model

    adim = 0
    if KAYIT.exists():
        k = torch.load(KAYIT, map_location="cpu")
        model.load_state_dict(k["model"])
        opt.load_state_dict(k["opt"])
        adim = k["adim"]
        del k
        print(f"Kayittan devam: adim {adim}")

    toplam = TUR * len(egitim) // (MIKRO * BIRIKTIR * baglam)
    print(f"Veri: {len(egitim) / 1e6:,.0f}M token, toplam {toplam:,} adim")

    dur = []
    signal.signal(signal.SIGINT, lambda *_: dur.append(1))  # adim bitince dur

    basla, ilk = time.time(), adim
    while adim < toplam and not dur:
        for grup in opt.param_groups:
            grup["lr"] = lr_hesapla(adim, toplam)
        kayip_top = 0.0
        for _ in range(BIRIKTIR):
            x, y = ornek_al(egitim, baglam)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                _, kayip = ileri(x, y)
            (kayip / BIRIKTIR).backward()
            kayip_top += kayip.item() / BIRIKTIR
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        adim += 1

        if adim % 10 == 0:
            derece = sicaklik()
            if derece > AZAMI_SICAKLIK:
                print(f"Kart {derece}°C: kaydedip duruyorum.")
                dur.append(1)
            adim_sn = (time.time() - basla) / (adim - ilk)
            hiz = MIKRO * BIRIKTIR * baglam / adim_sn
            kalan = (toplam - adim) * adim_sn / 3600
            print(f"adim {adim:,}/{toplam:,}  kayip {kayip_top:.3f}  "
                  f"{hiz:,.0f} token/sn  kalan {kalan:.1f} saat", flush=True)
        if adim % KAYIT_ARALIGI == 0:
            kaydet(model, opt, adim)
        if adim % OLCUM_ARALIGI == 0:
            print(f"--- dogrulama kaybi {olc(model, dogrulama):.3f}")
            print(f"--- {yaz(model, tok)}\n", flush=True)

    kaydet(model, opt, adim)
    print(f"Kaydedildi: adim {adim} -> {KAYIT}")


if __name__ == "__main__":
    main()
