import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';

class Mesaj {
  Mesaj(this.metin, this.benden);
  String metin;
  final bool benden;
}

class Konusma {
  Konusma() : mesajlar = [];
  Konusma.jsondan(Map<String, dynamic> j)
      : mesajlar = [for (final m in j['m']) Mesaj(m[0], m[1])];

  final List<Mesaj> mesajlar;
  String get baslik => mesajlar.isEmpty ? 'Yeni sohbet' : mesajlar.first.metin;
  Map<String, dynamic> json() => {
        'm': [for (final m in mesajlar) [m.metin, m.benden]]
      };
}

const renkler = [
  Colors.teal,
  Colors.indigo,
  Colors.deepPurple,
  Colors.pink,
  Colors.orange,
  Colors.green,
];

/// Sohbet gecmisi ve vurgu rengi; yalniz cihazda tek bir JSON dosyasi.
class Depo {
  static final renk = ValueNotifier<int>(0);
  static final konusmalar = <Konusma>[];

  static Future<File> _dosya() async => File(
      '${(await getApplicationSupportDirectory()).path}/sohbetler.json');

  static Future<void> yukle() async {
    try {
      final f = await _dosya();
      if (!await f.exists()) return;
      final j = jsonDecode(await f.readAsString());
      renk.value = (j['renk'] as int).clamp(0, renkler.length - 1);
      konusmalar.addAll([for (final k in j['k']) Konusma.jsondan(k)]);
    } catch (e) {
      debugPrint('Gecmis okunamadi: $e');
    }
  }

  static Future<void> _sira = Future.value();

  // Kayitlar sirayla yazilir, ust uste binip dosyayi bozmasin.
  static Future<void> kaydet() => _sira = _sira.then((_) async {
        final f = await _dosya();
        final gecici = File('${f.path}.tmp');
        await gecici.writeAsString(jsonEncode({
          'renk': renk.value,
          'k': [for (final k in konusmalar) k.json()],
        }));
        await gecici.rename(f.path);
      }).catchError((Object e) => debugPrint('Kaydedilemedi: $e'));
}
