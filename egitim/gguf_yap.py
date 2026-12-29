"""kayit/sohbet.pt -> kai-110m-bf16.gguf + Modelfile (llama.cpp / Ollama icin)
Kullanim:  pip install gguf
           python egitim/gguf_yap.py
"""
import hashlib
import json
from pathlib import Path

import torch
from gguf import GGMLQuantizationType, GGUFWriter

from model import AYARLAR

KOK = Path(__file__).parent.parent
CIKTI = KOK / "kai-110m-bf16.gguf"
a = AYARLAR["100m"]
agirlik = torch.load(KOK / "kayit" / "sohbet.pt", map_location="cpu")["model"]
tok = json.loads((KOK / "tokenizer.json").read_text(encoding="utf-8"))

# sozluk (id sirasiyla), ozel isaretler ve birlestirme kurallari
sozluk = dict(tok["model"]["vocab"])
ozel = {t["content"]: t["id"] for t in tok["added_tokens"]}
sozluk.update(ozel)
parcalar = [f"<|bos_{i}|>" for i in range(a.sozluk)]
for metin, i in sozluk.items():
    parcalar[i] = metin
turler = [3 if p in ozel else 1 for p in parcalar]  # 3: kontrol, 1: normal
birlestirme = [m if isinstance(m, str) else " ".join(m) for m in tok["model"]["merges"]]

w = GGUFWriter(CIKTI, "llama")
w.add_name("Kai 110M")
w.add_context_length(a.baglam)
w.add_embedding_length(a.boyut)
w.add_block_count(a.katman)
w.add_feed_forward_length(a.gizli)
w.add_head_count(a.kafa)
w.add_head_count_kv(a.kafa)
w.add_rope_dimension_count(a.boyut // a.kafa)
w.add_rope_freq_base(10000.0)
w.add_layer_norm_rms_eps(1e-5)
w.add_vocab_size(a.sozluk)
w.add_file_type(32)  # cogunlukla BF16
w.add_tokenizer_model("gpt2")
w.add_tokenizer_pre("gpt-2")
w.add_token_list(parcalar)
w.add_token_types(turler)
w.add_token_merges(birlestirme)
w.add_eos_token_id(ozel["<|son|>"])
w.add_add_bos_token(False)


def matris(ad, t):
    t = t.to(torch.bfloat16).contiguous()
    w.add_tensor(ad, t.view(torch.uint8).numpy(), raw_dtype=GGMLQuantizationType.BF16)


def vektor(ad, t):
    w.add_tensor(ad, t.float().numpy())


def rope_sirasi(t):
    """Bizim yari-yari RoPE duzenini llama.cpp'nin ikili duzenine cevirir."""
    yari = a.boyut // a.kafa // 2
    return t.reshape(a.kafa, 2, yari, -1).transpose(1, 2).reshape(t.shape)


matris("token_embd.weight", agirlik["gomme.weight"])  # cikis katmani bununla ortak
for i in range(a.katman):
    b, g = f"bloklar.{i}.", f"blk.{i}."
    q, k, v = agirlik[b + "dikkat.qkv.weight"].chunk(3, dim=0)
    vektor(g + "attn_norm.weight", agirlik[b + "n1.agirlik"])
    matris(g + "attn_q.weight", rope_sirasi(q))
    matris(g + "attn_k.weight", rope_sirasi(k))
    matris(g + "attn_v.weight", v)
    matris(g + "attn_output.weight", agirlik[b + "dikkat.cikis.weight"])
    vektor(g + "ffn_norm.weight", agirlik[b + "n2.agirlik"])
    matris(g + "ffn_gate.weight", agirlik[b + "besleme.kapi.weight"])
    matris(g + "ffn_up.weight", agirlik[b + "besleme.yukari.weight"])
    matris(g + "ffn_down.weight", agirlik[b + "besleme.asagi.weight"])
vektor("output_norm.weight", agirlik["son.agirlik"])

w.write_header_to_file()
w.write_kv_data_to_file()
w.write_tensors_to_file()
w.close()

(KOK / "Modelfile").write_text(f'''FROM ./{CIKTI.name}
TEMPLATE """{{{{ range .Messages }}}}{{{{ if eq .Role "user" }}}}<|kullanici|>{{{{ .Content }}}}<|kai|>{{{{ else if eq .Role "assistant" }}}}{{{{ .Content }}}}<|son|>{{{{ end }}}}{{{{ end }}}}"""
PARAMETER stop "<|son|>"
PARAMETER temperature 0.6
PARAMETER top_k 40
PARAMETER repeat_penalty 1.2
PARAMETER num_ctx 1024
PARAMETER num_predict 200
''', encoding="utf-8")

# uygulamadaki models.json icin gereken bilgiler
with open(CIKTI, "rb") as f:
    ozet = hashlib.file_digest(f, "sha256").hexdigest()
print(f"{CIKTI.name}\nboyut_mb: {CIKTI.stat().st_size // 1_000_000}\nsha256: {ozet}")
