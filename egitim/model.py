"""Kai: sifirdan kucuk bir GPT (RoPE, RMSNorm, SwiGLU)."""
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint


@dataclass
class Ayar:
    sozluk: int = 32000   # tokenizer'daki parca sayisi
    boyut: int = 768      # her token'in vektor uzunlugu
    katman: int = 12
    kafa: int = 12        # dikkat (attention) kafasi
    gizli: int = 2048     # ileri besleme katmaninin genisligi
    baglam: int = 1024    # modelin ayni anda gordugu token sayisi
    checkpoint: bool = False  # True: daha az VRAM, biraz daha yavas


AYARLAR = {
    "mini": Ayar(boyut=256, katman=6, kafa=8, gizli=704),                             # ~13M
    "100m": Ayar(),                                                                   # ~110M
    "300m": Ayar(boyut=1152, katman=18, kafa=16, gizli=3072, checkpoint=True),        # ~323M
}


class RMSNorm(nn.Module):
    def __init__(self, boyut):
        super().__init__()
        self.agirlik = nn.Parameter(torch.ones(boyut))

    def forward(self, x):
        y = x.float()
        y = y * torch.rsqrt(y.pow(2).mean(-1, keepdim=True) + 1e-5)
        return y.type_as(x) * self.agirlik


def rope(x, cos, sin):
    """Token'in sirasini vektoru dondurerek kodlar."""
    a, b = x.chunk(2, dim=-1)
    return torch.cat((a * cos - b * sin, a * sin + b * cos), dim=-1).type_as(x)


class Dikkat(nn.Module):
    def __init__(self, a):
        super().__init__()
        self.kafa = a.kafa
        self.qkv = nn.Linear(a.boyut, 3 * a.boyut, bias=False)
        self.cikis = nn.Linear(a.boyut, a.boyut, bias=False)

    def forward(self, x, cos, sin):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, self.kafa, C // self.kafa).transpose(1, 2)
                   for t in self.qkv(x).chunk(3, dim=-1))
        q, k = rope(q, cos, sin), rope(k, cos, sin)
        y = F.scaled_dot_product_attention(q, k, v, is_causal=True)  # gelecegi gormez
        return self.cikis(y.transpose(1, 2).reshape(B, T, C))


class IleriBesleme(nn.Module):
    def __init__(self, a):
        super().__init__()
        self.kapi = nn.Linear(a.boyut, a.gizli, bias=False)
        self.yukari = nn.Linear(a.boyut, a.gizli, bias=False)
        self.asagi = nn.Linear(a.gizli, a.boyut, bias=False)

    def forward(self, x):
        return self.asagi(F.silu(self.kapi(x)) * self.yukari(x))


class Blok(nn.Module):
    def __init__(self, a):
        super().__init__()
        self.n1, self.n2 = RMSNorm(a.boyut), RMSNorm(a.boyut)
        self.dikkat = Dikkat(a)
        self.besleme = IleriBesleme(a)

    def forward(self, x, cos, sin):
        x = x + self.dikkat(self.n1(x), cos, sin)
        return x + self.besleme(self.n2(x))


class Kai(nn.Module):
    def __init__(self, a: Ayar):
        super().__init__()
        self.a = a
        self.gomme = nn.Embedding(a.sozluk, a.boyut)
        self.bloklar = nn.ModuleList(Blok(a) for _ in range(a.katman))
        self.son = RMSNorm(a.boyut)
        self.bas = nn.Linear(a.boyut, a.sozluk, bias=False)
        self.bas.weight = self.gomme.weight  # agirlik paylasimi
        self.apply(self._baslat)
        for ad, p in self.named_parameters():
            if ad.endswith(("cikis.weight", "asagi.weight")):
                nn.init.normal_(p, std=0.02 / (2 * a.katman) ** 0.5)

        yari = a.boyut // a.kafa // 2
        frekans = 1.0 / (10000 ** (torch.arange(yari).float() / yari))
        aci = torch.outer(torch.arange(a.baglam).float(), frekans)
        self.register_buffer("cos", aci.cos(), persistent=False)
        self.register_buffer("sin", aci.sin(), persistent=False)

    def _baslat(self, m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, std=0.02)

    def forward(self, idx, hedef=None):
        T = idx.shape[1]
        cos, sin = self.cos[:T], self.sin[:T]
        x = self.gomme(idx)
        for blok in self.bloklar:
            if self.a.checkpoint and self.training:
                x = checkpoint(blok, x, cos, sin, use_reentrant=False)
            else:
                x = blok(x, cos, sin)
        logit = self.bas(self.son(x))
        if hedef is None:
            return logit, None
        kayip = F.cross_entropy(logit.view(-1, logit.size(-1)), hedef.reshape(-1))
        return logit, kayip
