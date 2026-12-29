"""Kaynaktan cevap, "bilmiyorum" ve oneri ornekleri -> veri/ek.jsonl
Kullanim:  python egitim/ek_veri.py
Kaynak: MarulAI/Marul-SFT-TR (Apache 2.0) icindeki arac kullanilan konusmalar.
"""
import json
import random
import re
from pathlib import Path

from datasets import load_dataset

HEDEF = Path(__file__).parent.parent / "veri" / "ek.jsonl"
YASAK = re.compile(r"marul|yedikule|chatgpt|openai|gemini|claude|anthropic", re.I)
BILMIYOR = ["Verilen kaynakta bu bilgi yok.", "Bunu kaynakta bulamadım.",
            "Bu konuda emin değilim, kaynakta bir bilgi göremiyorum."]


def duz(v):
    """JSON arac sonucunu okunur metne cevirir."""
    if isinstance(v, dict):
        return "; ".join(f"{k}: {duz(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(map(duz, v))
    return str(v)


def ciftler(mesajlar):
    """(kaynak, soru, cevap): soru -> arac cagrisi -> arac sonucu -> cevap."""
    soru = kaynak = None
    for m in mesajlar:
        rol, metin = m.get("role"), (m.get("content") or "").strip()
        if rol == "user":
            soru, kaynak = metin, None
        elif rol == "tool":
            try:
                kaynak = duz(json.loads(metin))
            except ValueError:
                kaynak = metin
        elif rol == "assistant" and not m.get("tool_calls") and metin:
            if soru and kaynak:
                yield kaynak, soru, metin
            soru = kaynak = None


random.seed(0)
ornekler = []
for o in load_dataset("MarulAI/Marul-SFT-TR", split="train", streaming=True):
    for k, s, c in ciftler(o["messages"]):
        if len(k) <= 1500 and len(s + c) <= 800 and not YASAK.search(k + s + c):
            ornekler.append((k, s, c))

with open(HEDEF, "w", encoding="utf-8") as f:
    def yaz(soru, cevap):
        f.write(json.dumps({"mesajlar": [[soru, cevap]]}, ensure_ascii=False) + "\n")

    for k, s, c in ornekler:
        yaz(f"Kaynak: {k}\nSoru: {s}", c)
    # alakasiz kaynak + soru: uydurmak yerine bilmedigini soylesin
    for _ in range(len(ornekler) // 7):
        (k, _, _), (_, s, _) = random.sample(ornekler, 2)
        yaz(f"Kaynak: {k}\nSoru: {s}", random.choice(BILMIYOR))

    istek = ["Canım sıkılıyor, ne yapabilirim?", "Sıkıldım, bir öneri ver.",
             "Bugün ne yapsam?", "Boş vaktimde ne yapabilirim?", "Bana bir hobi öner."]
    fikir = ["kısa bir yürüyüşe çıkabilirsin", "merak ettiğin bir kitaba başlayabilirsin",
             "yeni bir yemek tarifi deneyebilirsin", "bir arkadaşını arayabilirsin",
             "sevdiğin bir müziği açıp odanı toplayabilirsin", "basit bir çizim yapabilirsin",
             "kısa bir film izleyebilirsin", "biraz spor yapabilirsin"]
    for _ in range(600):
        a, b = random.sample(fikir, 2)
        yaz(random.choice(istek), f"İstersen {a} ya da {b}. Hangisi sana daha yakın?")

print(f"{len(ornekler):,} kaynakli ornek -> {HEDEF}")
