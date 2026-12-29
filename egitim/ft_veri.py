"""Hazir Turkce sohbet setlerini indirip ayiklar -> veri/sohbet.jsonl
Kullanim:  python egitim/ft_veri.py
Kaynaklar: MarulAI/Marul-SFT-TR (Apache 2.0), VoidOaz/turkish-daily-dialogues-5k (CC BY 4.0)
"""
import json
import re
from pathlib import Path

from datasets import load_dataset

HEDEF = Path(__file__).parent.parent / "veri" / "sohbet.jsonl"
# baska asistan kimlikleri Kai'ninkiyle celismesin
YASAK = re.compile(r"marul|yedikule|chatgpt|openai|gemini|claude|anthropic", re.I)
AZAMI_HARF = 2500  # 1024 token'a rahat sigsin


def ayikla(mesajlar):
    """[[soru, cevap], ...] dondurur; uygun degilse None."""
    turlar, soru = [], None
    for m in mesajlar:
        rol, metin = m.get("role"), (m.get("content") or "").strip()
        if rol == "system":
            continue
        if m.get("tool_calls") or rol not in ("user", "assistant") or not metin:
            return None
        if rol == "user" and soru is None:
            soru = metin
        elif rol == "assistant" and soru is not None:
            turlar.append([soru, metin])
            soru = None
        else:
            return None
    tum = " ".join(s + " " + c for s, c in turlar)
    if not turlar or len(tum) > AZAMI_HARF or YASAK.search(tum):
        return None
    return turlar


with open(HEDEF, "w", encoding="utf-8") as f:
    for ad in ("VoidOaz/turkish-daily-dialogues-5k", "MarulAI/Marul-SFT-TR"):
        alinan = 0
        for ornek in load_dataset(ad, split="train", streaming=True):
            if turlar := ayikla(ornek["messages"]):
                f.write(json.dumps({"mesajlar": turlar}, ensure_ascii=False) + "\n")
                alinan += 1
        print(f"{ad}: {alinan:,} konusma")
print("->", HEDEF)
