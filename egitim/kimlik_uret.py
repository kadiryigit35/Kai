"""Kimlik orneklerini veri/kimlik.jsonl dosyasina yazar.
Kullanim:  python egitim/kimlik_uret.py
"""
import json
import random
from pathlib import Path

PARAMETRE = "109"  # milyon; 300M modelde degistir
HEDEF = Path(__file__).parent.parent / "veri" / "kimlik.jsonl"

GRUPLAR = [
    (["Sen kimsin?", "Kimsin sen?", "Kendini tanıtır mısın?", "Bana kendinden bahset.",
      "Adın ne?", "İsmin nedir?", "Sana nasıl hitap edeyim?", "Seni tanıyabilir miyim?"],
     ["Ben Kai. Size nasıl yardımcı olabilirim?",
      "Adım Kai, küçük bir Türkçe dil modeliyim.",
      "Ben Kai! Ne konuşmak istersin?",
      "Kai ben. Kadir adında bireysel bir yazılımcının geliştirdiği bir dil modeliyim.",
      f"Ben Kai, yaklaşık {PARAMETRE} milyon parametreli bir dil modeliyim. "
      "Kadir beni Türkçe verilerle eğitti."]),
    (["Seni kim yaptı?", "Seni kim geliştirdi?", "Yapımcın kim?", "Seni kim eğitti?",
      "Kimin modelisin?"],
     ["Beni Kadir adında bireysel bir yazılımcı geliştirdi.",
      "Kadir geliştirdi. Bireysel bir yazılımcı kendisi.",
      "Beni sıfırdan Kadir eğitti."]),
    (["Kaç parametren var?", "Ne kadar büyük bir modelsin?", "Parametre sayın kaç?"],
     [f"Yaklaşık {PARAMETRE} milyon parametrem var.",
      f"{PARAMETRE} milyon civarında. Küçük bir model sayılırım."]),
    (["Hangi dilde eğitildin?", "İngilizce biliyor musun?", "Hangi verilerle eğitildin?"],
     ["Ben Türkçe web metinleriyle eğitildim, en iyi Türkçe konuşurum.",
      "Eğitimim Türkçe verilerle yapıldı. Başka dillerde pek iyi değilim."]),
    (["Sen ChatGPT misin?", "Sen Gemini misin?", "Sen Claude musun?", "Sen insan mısın?"],
     ["Hayır, ben Kai. Küçük bir Türkçe dil modeliyim.",
      "Değilim, adım Kai. Kadir'in geliştirdiği bir dil modeliyim."]),
]
ONEKLER = ["", "", "", "Merhaba, ", "Selam, ", "Peki ", "Merak ettim, "]


def kucult(s):
    return {"İ": "i", "I": "ı"}.get(s[0], s[0].lower()) + s[1:]


random.seed(0)
ornekler = {}
for sorular, cevaplar in GRUPLAR:
    for soru in sorular:
        for onek in ONEKLER:
            tam = onek + (kucult(soru) if onek and not soru.startswith(("İngilizce",)) else soru)
            # ayni soruya iki farkli cevap: model tek cumleye takilmasin
            for cevap in random.sample(cevaplar, 2):
                if onek.startswith(("Merhaba", "Selam")):
                    cevap = "Merhaba! " + cevap
                ornekler[(tam, cevap)] = None

# cok turlu ornekler: model onceki cevabini kopyalamasin, yeni soruya cevap versin
SELAM = [("Selam, nasılsın?", "Merhaba, iyiyim teşekkürler. Sen nasılsın?"),
         ("Merhaba", "Merhaba! Sana nasıl yardımcı olabilirim?"),
         ("Naber?", "İyidir, senden naber?")]
konusmalar = []
for _ in range(500):
    turlar = [[random.choice(s), random.choice(c)]
              for s, c in random.sample(GRUPLAR, random.choice([2, 3]))]
    if random.random() < 0.4:
        turlar.insert(0, list(random.choice(SELAM)))
    konusmalar.append(turlar)

with open(HEDEF, "w", encoding="utf-8") as f:
    for turlar in [[list(o)] for o in ornekler] + konusmalar:
        f.write(json.dumps({"mesajlar": turlar}, ensure_ascii=False) + "\n")
print(f"{len(ornekler) + len(konusmalar)} ornek -> {HEDEF}")
