"""Kai icin 32.000 parcalik BPE tokenizer egitir, tokenizer.json yazar.
Kullanim:  python tokenizer_egit.py
"""
import json
from pathlib import Path

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

KOK = Path(__file__).parent.parent


def ornekler():
    # dosyanin geneline yayilmis olsun diye her 8. belge (~1 GB)
    with open(KOK / "veri" / "egitim.jsonl", encoding="utf-8") as f:
        for i, satir in enumerate(f):
            if i % 8 == 0:
                yield json.loads(satir)["text"]


tok = Tokenizer(models.BPE())
tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tok.decoder = decoders.ByteLevel()
egitici = trainers.BpeTrainer(
    vocab_size=32000,
    special_tokens=["<|son|>", "<|kullanici|>", "<|kai|>"],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
)
tok.train_from_iterator(ornekler(), egitici)
tok.save(str(KOK / "tokenizer.json"))

deneme = "Merhaba Kai, İstanbul'da hava nasıl?"
kod = tok.encode(deneme)
print(f"Sozluk: {tok.get_vocab_size():,}")
print(kod.tokens)
print(tok.decode(kod.ids))
