import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';

// GitHub deposu: "kullaniciadi/depo"
const depo = 'kadiryigit35/Kai';
const listeAdresi = 'https://api.github.com/repos/$depo/releases?per_page=100';

class Model {
  /// GitHub Release'e yuklenmis bir .gguf dosyasi.
  Model(Map<String, dynamic> j)
      : ad = (j['name'] as String).replaceFirst(RegExp(r'\.gguf$'), ''),
        url = j['browser_download_url'],
        boyutMb = (j['size'] as int) ~/ 1000000,
        sha = (j['digest'] as String?)?.replaceFirst('sha256:', '');

  final String ad, url;
  final String? sha;
  final int boyutMb;

  Future<File> dosya() async {
    final klasor = await getApplicationSupportDirectory();
    return File('${klasor.path}/${Uri.parse(url).pathSegments.last}');
  }

  /// Yarim kalan indirme kaldigi yerden devam eder, sonunda sha256 kontrol edilir.
  Future<void> indir(void Function(double) ilerleme) async {
    final hedef = await dosya();
    final yarim = File('${hedef.path}.part');
    var inen = await yarim.exists() ? await yarim.length() : 0;
    final istemci = http.Client();
    try {
      final istek = http.Request('GET', Uri.parse(url));
      if (inen > 0) istek.headers['Range'] = 'bytes=$inen-';
      final cevap = await istemci.send(istek);
      // 416: dosya zaten tamam, dogrudan kontrole gec
      if (cevap.statusCode != 416) {
        if (cevap.statusCode != 200 && cevap.statusCode != 206) {
          throw Exception('Indirme hatasi: ${cevap.statusCode}');
        }
        final devam = cevap.statusCode == 206;
        if (!devam) inen = 0;
        final toplam = inen + (cevap.contentLength ?? boyutMb * 1000000);
        final yaz =
            yarim.openWrite(mode: devam ? FileMode.append : FileMode.write);
        try {
          await yaz.addStream(cevap.stream.map((parca) {
            inen += parca.length;
            ilerleme((inen / toplam).clamp(0.0, 1.0));
            return parca;
          }));
        } finally {
          await yaz.close();
        }
      }
    } finally {
      istemci.close();
    }
    if (sha != null) {
      final ozet = await sha256.bind(yarim.openRead()).first;
      if (ozet.toString() != sha) {
        await yarim.delete();
        throw Exception('Dosya bozuk, tekrar indir');
      }
    }
    await yarim.rename(hedef.path);
  }
}

/// Butun release'lerdeki .gguf dosyalari.
List<Model> _coz(String metin) => [
      for (final surum in jsonDecode(metin))
        for (final dosya in surum['assets'])
          if ((dosya['name'] as String).endsWith('.gguf')) Model(dosya),
    ];

Future<List<Model>> listeyiAl() async {
  final klasor = await getApplicationSupportDirectory();
  final kopya = File('${klasor.path}/surumler.json');
  try {
    final cevap = await http
        .get(Uri.parse(listeAdresi))
        .timeout(const Duration(seconds: 8));
    if (cevap.statusCode != 200) {
      throw Exception('Model listesi alinamadi (${cevap.statusCode})');
    }
    final metin = utf8.decode(cevap.bodyBytes);
    final liste = _coz(metin);
    await kopya.writeAsString(metin);
    return liste;
  } catch (_) {
    // internet yoksa veya GitHub sinirina takilinca son listeyi kullan
    if (await kopya.exists()) return _coz(await kopya.readAsString());
    rethrow;
  }
}
