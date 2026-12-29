# Kai

Sıfırdan, Türkçe veriyle eğittiğim küçük bir dil modeli ve onu cihazda çalıştıracak
Android/Windows uygulaması.

Bunu büyük modellerle yarışmak için yapmadım. Bir dil modelinin içinde ne olup bittiğini
kurcalayarak öğrenmek istedim; burası benim kum havuzum. Tek bir ekran kartıyla nereye
kadar gidilebileceğini merak ediyorsanız hoş geldiniz.

> **Durum:** ilk sürüm. Ön eğitim, sohbet ince ayarı ve cihazda çalıştırma hazır.
> APK, Windows kurulumu ve model dosyası **Releases** sayfasında.

## Ne bekleyebilirsiniz?

Kai küçük bir model. Yanlış bilgi uydurabilir, konuyu dağıtabilir; kod ve matematik için
tasarlanmadı. Önemli bir konuda cevabına güvenmeyin.

## Model

- Yaklaşık 109,5 milyon parametre (RoPE, RMSNorm, SwiGLU)
- 32.000 parçalık BPE tokenizer
- Bağlam: 1024 token
- Ön eğitim: yaklaşık 1,73 milyar token Türkçe web metni
- Donanım: tek bir RTX 4070 SUPER

Model dosyaları **Releases** sayfasında. Uygulama, oraya yüklenen her `.gguf` dosyasını
"Model seç" ekranında kendiliğinden listeler.

## Eğitimi tekrarlamak

Önce CUDA destekli PyTorch kurun, sonra:

```
pip install -r requirements.txt
python egitim/veri.py 9          # veriyi indir
python egitim/tokenizer_egit.py  # tokenizer
python egitim/tokenlestir.py     # metni token'lara çevir
python egitim/egit.py            # ön eğitim (Ctrl+C ile durur, kaldığı yerden devam eder)
python egitim/ft_veri.py         # sohbet verisi
python egitim/ek_veri.py         # kaynaklı cevap örnekleri
python egitim/kimlik_uret.py     # kimlik örnekleri
python egitim/ince_ayar.py       # sohbet ince ayarı
python egitim/sohbet.py          # sohbet et
python egitim/gguf_yap.py        # GGUF + Modelfile
```

`araclar/` klasöründe web araması (`ara.py`) ve hesap makinesi (`hesap.py`) var.

## Uygulama

`uygulama/` klasöründeki Flutter projesinde sohbet geçmişi, model indirme ve vurgu rengi
seçimi var.

```
cd uygulama
flutter pub get
flutter run
```

## Veri kaynakları

- [FineWeb2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) (`tur_Latn`),
  ODC-By 1.0; kullanımı ayrıca
  [Common Crawl kullanım şartlarına](https://commoncrawl.org/terms-of-use) tabidir.
- [MarulAI/Marul-SFT-TR](https://huggingface.co/datasets/MarulAI/Marul-SFT-TR), Apache 2.0.
- [VoidOaz/turkish-daily-dialogues-5k](https://huggingface.co/datasets/VoidOaz/turkish-daily-dialogues-5k),
  CC BY 4.0.

Sohbet verileri filtrelenip yeniden biçimlendirilerek kullanıldı.

## Lisans

Kod: MIT (bkz. `LICENSE`).
