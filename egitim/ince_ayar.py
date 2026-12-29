"""Sohbet ince ayari: kayit/son.pt -> kayit/sohbet.pt
Kullanim:  python egitim/ince_ayar.py     (Ctrl+C: kaydedip cikar, tekrar calistirinca devam)
"""
import json
import math
import os
import random
import signal
from pathlib import Path

import torch
import torch.nn.functional as F
from tokenizers import Tokenizer

from model import AYARLAR, Kai

MIKRO, BIRIKTIR = 8, 4     # guncelleme basina 32 konusma
TUR = 3
LR = 5e-5
KIMLIK_KATI = 3            # az sayidaki kimlik ornegi kaybolmasin

KOK = Path(__file__).parent.parent
CIKTI = KOK / "kayit" / "sohbet.pt"
tok = Tokenizer.from_file(str(KOK / "tokenizer.json"))
KUL, ASISTAN, SON = (tok.token_to_id(t) for t in ("<|kullanici|>", "<|kai|>", "<|son|>"))


def hazirla(turlar):
    """Kayip yalniz Kai'nin cevabindan (ve bitis isaretinden) hesaplanir."""
    ids, maske = [], []
    for soru, cevap in turlar:
        s = [KUL] + tok.encode(soru).ids + [ASISTAN]
        c = tok.encode(cevap).ids + [SON]
        ids += s + c
        maske += [False] * len(s) + [True] * len(c)
    # hedef bir sonraki token; cevap disindakiler yok sayilir
    hedef = [t if m else -100 for t, m in zip(ids[1:], maske[1:])]
    return ids[:-1], hedef


def oku():
    veri = []
    with open(KOK / "veri" / "sohbet.jsonl", encoding="utf-8") as f:
        veri += [json.loads(s)["mesajlar"] for s in f]
    with open(KOK / "veri" / "kimlik.jsonl", encoding="utf-8") as f:
        kimlik = [json.loads(s)["mesajlar"] for s in f]
    with open(KOK / "veri" / "ek.jsonl", encoding="utf-8") as f:
        veri += [json.loads(s)["mesajlar"] for s in f]
    random.Random(1).shuffle(veri)
    dogrulama, veri = veri[:500], veri[500:] + kimlik * KIMLIK_KATI
    hazir = [hazirla(t) for t in veri]
    return ([h for h in hazir if len(h[0]) <= 1024],
            [h for h in map(hazirla, dogrulama) if len(h[0]) <= 1024])


def yigin(ornekler):
    uzun = max(len(g) for g, _ in ornekler)
    x = torch.tensor([g + [SON] * (uzun - len(g)) for g, _ in ornekler], device="cuda")
    y = torch.tensor([h + [-100] * (uzun - len(h)) for _, h in ornekler], device="cuda")
    return x, y


def kayip_hesapla(model, ornekler):
    x, y = yigin(ornekler)
    with torch.autocast("cuda", dtype=torch.bfloat16):
        logit, _ = model(x)
    return F.cross_entropy(logit.float().flatten(0, 1), y.flatten())


def kaydet(model, opt, adim):
    gecici = CIKTI.with_suffix(".tmp")
    torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "adim": adim}, gecici)
    os.replace(gecici, CIKTI)


def main():
    veri, dogrulama = oku()
    grup = MIKRO * BIRIKTIR
    toplam = TUR * (len(veri) // grup)
    print(f"{len(veri):,} egitim ornegi, {toplam:,} adim")

    model = Kai(AYARLAR["100m"]).cuda().train()
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01, fused=True)
    kayit = torch.load(CIKTI if CIKTI.exists() else KOK / "kayit" / "son.pt", map_location="cpu")
    model.load_state_dict(kayit["model"])
    adim = 0
    if CIKTI.exists():
        opt.load_state_dict(kayit["opt"])
        adim = kayit["adim"]
        print(f"Kayittan devam: adim {adim}")
    del kayit

    dur = []
    signal.signal(signal.SIGINT, lambda *_: dur.append(1))
    sira, tur = [], -1
    while adim < toplam and not dur:
        yeni_tur, yer = divmod(adim, len(veri) // grup)
        if yeni_tur != tur:
            tur = yeni_tur
            sira = list(range(len(veri)))
            random.Random(tur).shuffle(sira)
        for g in opt.param_groups:
            g["lr"] = LR * min(1, (adim + 1) / 100) * (0.55 + 0.45 * math.cos(math.pi * adim / toplam))
        secilen = [veri[i] for i in sira[yer * grup:(yer + 1) * grup]]
        top = 0.0
        for i in range(0, grup, MIKRO):
            kayip = kayip_hesapla(model, secilen[i:i + MIKRO]) / BIRIKTIR
            kayip.backward()
            top += kayip.item()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        adim += 1

        if adim % 20 == 0:
            print(f"adim {adim:,}/{toplam:,}  kayip {top:.3f}", flush=True)
        if adim % 500 == 0:
            model.eval()
            with torch.no_grad():
                olcum = [kayip_hesapla(model, dogrulama[i:i + MIKRO]).item()
                         for i in range(0, 200, MIKRO)]
            model.train()
            print(f"--- dogrulama kaybi {sum(olcum) / len(olcum):.3f}")
            kaydet(model, opt, adim)

    kaydet(model, opt, adim)
    print(f"Kaydedildi: adim {adim} -> {CIKTI}")


if __name__ == "__main__":
    main()
