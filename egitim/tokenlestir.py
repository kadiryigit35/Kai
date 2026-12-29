"""veri/*.jsonl dosyalarini token numaralarina cevirip veri/*.bin yazar.
Kullanim:  python tokenlestir.py
"""
import json
import os
from itertools import islice
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

KOK = Path(__file__).parent.parent
tok = Tokenizer.from_file(str(KOK / "tokenizer.json"))
SON = tok.token_to_id("<|son|>")

for ad in ("dogrulama", "egitim"):
    hedef = KOK / "veri" / f"{ad}.bin"
    gecici = KOK / "veri" / f"{ad}.bin.tmp"  # yarim kalirsa .bin olusmaz
    belge = toplam = 0
    with open(KOK / "veri" / f"{ad}.jsonl", encoding="utf-8") as giris, open(gecici, "wb") as cikis:
        while satirlar := list(islice(giris, 1000)):
            metinler = [json.loads(s)["text"] for s in satirlar]
            for kod in tok.encode_batch_fast(metinler, add_special_tokens=False):
                dizi = np.array(kod.ids + [SON], dtype=np.uint16)
                dizi.tofile(cikis)
                toplam += len(dizi)
            belge += len(satirlar)
            if belge % 50000 == 0:
                print(f"{ad}: {belge:,} belge, {toplam / 1e6:,.0f}M token", flush=True)
    os.replace(gecici, hedef)
    print(f"{ad} bitti: {toplam:,} token -> {hedef}")
