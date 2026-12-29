import 'package:llamadart/llamadart.dart';

import 'modeller.dart';

/// Indirmeden denemek icin:  flutter run --dart-define=KAI_GGUF=D:/Kai/kai-110m-bf16.gguf
const testYolu = String.fromEnvironment('KAI_GGUF');

/// Modeli llama.cpp (llamadart) ile cihazda calistirir.
class Motor {
  Model? model;
  LlamaEngine? _motor;

  Future<void> yukle(Model m) async {
    await _ac((await m.dosya()).path);
    model = m;
  }

  Future<void> _ac(String yol) async {
    await _motor?.dispose();
    _motor = null;
    model = null;
    _motor = await LlamaEngine.load(
      LlamaModel(ModelSource.parse(yol)),
      params: const ModelParams(contextSize: 1024),
    );
  }

  /// Cevabi parca parca verir. kaynak: web aramasindan gelen metin.
  Stream<String> uret(String soru, {String? kaynak}) async* {
    if (_motor == null && testYolu.isNotEmpty) await _ac(testYolu);
    final motor = _motor;
    if (motor == null) {
      yield 'Önce üstten bir model seç.';
      return;
    }

    // Egitimdeki bicimin aynisi (bkz. egitim/sohbet.py).
    // Kullanici metnindeki ozel isaretleri etkisizlestir.
    String duz(String s) => s.replaceAll('<|', '< |');
    var metin = duz(soru);
    if (kaynak != null) {
      final k = duz(kaynak);
      metin = 'Kaynak: ${k.length > 900 ? k.substring(0, 900) : k}\nSoru: $metin';
    }
    // 1024 token'lik baglama sigsin
    if (metin.length > 1500) metin = metin.substring(metin.length - 1500);

    final akis = motor.generate(
      '<|kullanici|>$metin<|kai|>',
      params: GenerationParams(
        maxTokens: 200,
        temp: kaynak == null ? 0.6 : 0.15,
        topK: 40,
        penalty: kaynak == null ? 1.2 : 1.05,
        stopSequences: const ['<|son|>'],
      ),
    );

    if (kaynak == null) {
      yield* akis;
    } else {
      // kaynakli cevapta yalniz ilk cumle
      final cevap = (await akis.join()).trim();
      yield cevap.split(RegExp(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])')).first;
    }
  }
}
