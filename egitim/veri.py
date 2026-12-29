"""FineWeb2 Turkce verisini akis halinde indirir, temizler, veri/ klasorune yazar.
Kullanim:  python egitim/veri.py 0.1    (deneme, 0.1 GB)
           python egitim/veri.py 9      (asil veri, ~9 GB)
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

from datasets import load_dataset

HEDEF = float(sys.argv[1] if len(sys.argv) > 1 else 0.1) * 1e9
KLASOR = Path(__file__).parent.parent / "veri"
KLASOR.mkdir(exist_ok=True)


# site kalintilari: kisa satirda bunlardan biri varsa satiri at
KALINTI = re.compile(
    r"çerez|cookie|sepete ekle|tüm hakları saklı|üye ol|giriş yap|devamını oku|"
    r"yorum yaz|yorum yap|hemen tıkla|whatsapp|şifremi unuttum|favorilere ekle", re.I)


def satirlari_ayikla(metin):
    kalan, gorulen = [], set()
    for satir in metin.split("\n"):
        s = satir.strip()
        if s.count("|") >= 2 or (len(s) < 120 and KALINTI.search(s)):
            continue  # tablo satiri ya da menu/reklam
        if len(s) > 20:
            if s in gorulen:  # belge icinde tekrar eden satir
                continue
            gorulen.add(s)
        kalan.append(s)
    return "\n".join(kalan)


def temizle(metin):
    metin = unicodedata.normalize("NFC", metin)
    metin = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u200b\ufeff]", "", metin)
    metin = re.sub(r"[ \t\xa0]+", " ", metin)
    metin = satirlari_ayikla(metin)
    return re.sub(r"\n\s*\n+", "\n\n", metin).strip()


def uygun(metin):
    if len(metin) < 200:
        return False
    # fiyat listesi, skor tablosu gibi rakam yigini belgeler
    if sum(k.isdigit() for k in metin) / len(metin) > 0.15:
        return False
    # Turkce'ye ozgu harfler neredeyse hic yoksa (or. "ascii Turkce") atla
    return sum(metin.count(h) for h in "çğışöüİ") / len(metin) > 0.03


akis = load_dataset("HuggingFaceFW/fineweb-2", name="tur_Latn", split="train", streaming=True)
gorulen = set()
boyut = adet = 0

with open(KLASOR / "egitim.jsonl", "w", encoding="utf-8") as egitim, \
     open(KLASOR / "dogrulama.jsonl", "w", encoding="utf-8") as dogrulama:
    for ornek in akis:
        metin = temizle(ornek["text"])
        if not uygun(metin):
            continue
        ozet = hashlib.blake2b(metin.encode(), digest_size=8).digest()
        if ozet in gorulen:  # ayni belgeyi iki kez alma
            continue
        gorulen.add(ozet)
        adet += 1
        dosya = dogrulama if adet % 1000 == 0 else egitim
        dosya.write(json.dumps({"text": metin}, ensure_ascii=False) + "\n")
        boyut += len(metin.encode())
        if adet % 10000 == 0:
            print(f"{adet:,} belge  {boyut / 1e9:.2f} GB", flush=True)
        if boyut >= HEDEF:
            break

print(f"Bitti: {adet:,} belge, {boyut / 1e9:.2f} GB -> {KLASOR}")
