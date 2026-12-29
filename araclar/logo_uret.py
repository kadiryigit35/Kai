"""K logosunu uretip Android ve Windows simgelerinin uzerine yazar.
Kurulum: pip install pillow     Kullanim: python araclar/logo_uret.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

KOK = Path(__file__).parent.parent / "uygulama"

resim = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
c = ImageDraw.Draw(resim)
c.rounded_rectangle((0, 0, 1023, 1023), radius=230, fill=(0, 0, 0))
for uclar in ([(350, 270), (350, 754)], [(700, 270), (370, 540)], [(490, 450), (710, 754)]):
    c.line(uclar, fill="white", width=110)
    for x, y in uclar:  # yuvarlak uclar
        c.ellipse((x - 55, y - 55, x + 55, y + 55), fill="white")

for ad, boy in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    hedef = KOK / "android/app/src/main/res" / f"mipmap-{ad}" / "ic_launcher.png"
    resim.resize((boy, boy), Image.LANCZOS).save(hedef)
resim.save(KOK / "windows/runner/resources/app_icon.ico",
           sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (256, 256)])
print("Logo yazildi.")
