"""Internette arar, soruyla en alakali paragraflari secer (Kai'ye verilecek kaynak).
Kurulum:   pip install ddgs trafilatura
Kullanim:  python ara.py "Ayasofya ne zaman yapildi"
"""
import re
import sys

import trafilatura
from ddgs import DDGS


def _kokler(metin):
    # Turkce ekler yuzunden kelimelerin ilk 5 harfini karsilastir
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    return {k[:5] for k in re.findall(r"\w+", metin) if len(k) > 2}


def ara(soru: str, sayfa=3, paragraf=2, azami_harf=1500):
    """[(puan, adres, paragraf), ...] dondurur, en alakali en basta."""
    # soru kelimeleri paragraf secerken yanilticidir
    aranan = _kokler(soru) - _kokler("zaman nedir kimdir nasıl neden hangi nerede kaçtır")
    tarih_sorusu = "ne zaman" in soru.lower() or "hangi yıl" in soru.lower()
    adaylar = []
    try:
        sonuclar = DDGS().text(soru, region="tr-tr", max_results=sayfa + 2)
    except Exception as hata:  # sonuc yoksa ya da engellenirse sohbet cokmesin
        print("(arama yapilamadi:", hata, ")")
        return []
    for sonuc in sonuclar:
        adres = sonuc["href"]
        indirilen = trafilatura.fetch_url(adres) if adres.startswith("http") else None
        metin = (trafilatura.extract(indirilen) if indirilen else None) or sonuc["body"]
        uzunlar = [p for p in metin.split("\n") if len(p) >= 80]
        for sira, p in enumerate(uzunlar):
            kirpik = p[:azami_harf // paragraf]
            puan = len(aranan & _kokler(kirpik))
            if puan and sira < 3:
                puan += 2  # ozet bilgi genelde sayfanin basindadir
            if puan and tarih_sorusu and re.search(r"\b[1-9]\d{2,3}\b", kirpik):
                puan += 2  # tarih sorusunda yil iceren paragraf
            adaylar.append((puan, adres, p[:azami_harf // paragraf]))
    adaylar.sort(key=lambda a: a[0], reverse=True)
    return adaylar[:paragraf]


if __name__ == "__main__":
    for puan, adres, p in ara(" ".join(sys.argv[1:])):
        print(f"[{puan}] {adres}\n{p}\n")
