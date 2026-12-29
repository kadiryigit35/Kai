import 'dart:convert';

import 'package:http/http.dart' as http;

/// Mesaj yalniz bir islemse ("12,5 * (3+4)") sonucu verir, degilse null.
String? hesapla(String metin) {
  final s = metin
      .replaceAll(' ', '')
      .replaceAll(',', '.')
      .replaceAll('×', '*')
      .replaceAll('÷', '/');
  if (!RegExp(r'^[-\d.+*/()]+$').hasMatch(s) ||
      !RegExp(r'\d[+*/-]|\)[+*/-]').hasMatch(s)) {
    return null;
  }
  var i = 0;
  bool al(String c) {
    if (i < s.length && s[i] == c) {
      i++;
      return true;
    }
    return false;
  }

  late double Function() toplam;
  double deger() {
    if (al('-')) return -deger();
    if (al('(')) {
      final d = toplam();
      if (!al(')')) throw const FormatException();
      return d;
    }
    final m = RegExp(r'\d+(\.\d+)?').matchAsPrefix(s, i);
    if (m == null) throw const FormatException();
    i = m.end;
    return double.parse(m[0]!);
  }

  double carpim() {
    var d = deger();
    while (true) {
      if (al('*')) {
        d *= deger();
      } else if (al('/')) {
        d /= deger();
      } else {
        return d;
      }
    }
  }

  toplam = () {
    var d = carpim();
    while (true) {
      if (al('+')) {
        d += carpim();
      } else if (al('-')) {
        d -= carpim();
      } else {
        return d;
      }
    }
  };

  try {
    final d = toplam();
    if (i != s.length || !d.isFinite) return null;
    return d == d.roundToDouble() ? d.toStringAsFixed(0) : '$d';
  } on FormatException {
    return null;
  }
}

/// DuckDuckGo'dan ilk iki sonucun ozetini alir. Sayfa yapisi degisirse bozulabilir.
Future<String?> webAra(String soru) async {
  final cevap = await http.get(
    Uri.https('html.duckduckgo.com', '/html/', {'q': soru, 'kl': 'tr-tr'}),
    headers: {'User-Agent': 'Mozilla/5.0'},
  ).timeout(const Duration(seconds: 10));
  if (cevap.statusCode != 200) return null;
  final ozetler = RegExp(r'class="result__snippet"[^>]*>(.*?)</a>', dotAll: true)
      .allMatches(utf8.decode(cevap.bodyBytes))
      .take(2)
      .map((m) => m[1]!
          .replaceAll(RegExp(r'<[^>]+>'), '')
          .replaceAll('&#x27;', "'")
          .replaceAll('&quot;', '"')
          .replaceAll('&amp;', '&'));
  return ozetler.isEmpty ? null : ozetler.join('\n');
}
