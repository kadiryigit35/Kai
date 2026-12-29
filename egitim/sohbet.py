"""Ince ayarli Kai ile sohbet.
Kullanim:  python egitim/sohbet.py     (cikmak icin bos Enter)
"""
import re
import sys
from pathlib import Path

import torch
from tokenizers import Tokenizer

from model import AYARLAR, Kai

KOK = Path(__file__).parent.parent
CIHAZ = "cuda" if torch.cuda.is_available() else "cpu"
tok = Tokenizer.from_file(str(KOK / "tokenizer.json"))
KUL, ASISTAN, SON = (tok.token_to_id(t) for t in ("<|kullanici|>", "<|kai|>", "<|son|>"))
model = Kai(AYARLAR["100m"])
model.load_state_dict(torch.load(KOK / "kayit" / "sohbet.pt", map_location="cpu")["model"])
model.to(CIHAZ).eval()


@torch.no_grad()
def cevapla(idx, sicaklik=0.6, tekrar_cezasi=1.2):
    cevap = []
    for _ in range(200):
        x = torch.tensor([(idx + cevap)[-model.a.baglam:]], device=CIHAZ)
        logit = model(x)[0][0, -1].float()
        if cevap:
            gorulen = list(set(cevap[-100:]))
            d = logit[gorulen]
            logit[gorulen] = torch.where(d > 0, d / tekrar_cezasi, d * tekrar_cezasi)
        degerler, sira = torch.topk(logit / sicaklik, 40)
        yeni = sira[torch.multinomial(degerler.softmax(-1), 1)].item()
        if yeni == SON:
            break
        cevap.append(yeni)
    return cevap


gecmis = []
while soru := input("\nSen: ").strip():
    bilgi = re.search(r"\b(ne zaman|kaç|kaçtır|kimdir|nedir|nerede|neresi|hangi|nüfusu|fiyatı)\b", soru.lower())
    kendisi = re.search(r"\b(sen|seni|sana|senin|ben|bana|beni|canım|parametren|adın)\b", soru.lower())
    # ?soru her zaman arar; bilgi sorulari otomatik
    if soru.startswith("?") or (bilgi and not kendisi and not soru.startswith("Kaynak:")):
        sys.path.append(str(KOK / "araclar"))
        from ara import ara
        soru = soru.lstrip("?").strip()
        sonuc = ara(soru, paragraf=1, azami_harf=900)
        if sonuc:
            print("(kaynak:", sonuc[0][1] + ")")
            soru = f"Kaynak: {sonuc[0][2]}\nSoru: {soru}"
            gecmis = []
    gecmis += [KUL] + tok.encode(soru).ids + [ASISTAN]
    if soru.startswith("Kaynak:"):  # kaynakli cevap: az rastgelelik, tek cumle
        cevap = cevapla(gecmis[-800:], sicaklik=0.15, tekrar_cezasi=1.05)
        metin = re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", tok.decode(cevap).strip())[0]
        cevap = tok.encode(metin).ids
    else:
        cevap = cevapla(gecmis[-800:])
    print("Kai:", tok.decode(cevap))
    gecmis += cevap + [SON]
