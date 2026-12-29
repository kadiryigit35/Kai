import 'dart:convert';

import 'package:http/http.dart' as http;

/// Modelden once calisan araclar. Uygun arac yoksa null doner.
Future<String?> aracCalistir(String metin) async {
  final s = metin.replaceAll('İ', 'i').toLowerCase().trim();

  if (RegExp(r'saat kaç|bugün (günlerden ne|ayın kaçı)|tarih ne').hasMatch(s)) {
    const gunler = [
      'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'
    ];
    final t = DateTime.now();
    String iki(int n) => '$n'.padLeft(2, '0');
    return '${iki(t.day)}.${iki(t.month)}.${t.year} ${gunler[t.weekday - 1]}, '
        'saat ${iki(t.hour)}:${iki(t.minute)}';
  }

  // "izmir hava durumu", "ankara'da hava nasıl"
  final m = RegExp(r"^([^\s'’]+)(?:['’][dt][ae])?\s+hava (durumu|nasıl)")
      .firstMatch(s);
  if (m == null) return null;
  try {
    final yer = await _json('geocoding-api.open-meteo.com', '/v1/search',
        {'name': m[1]!, 'count': '1', 'language': 'tr'});
    final y = yer['results'][0];
    final h = await _json('api.open-meteo.com', '/v1/forecast', {
      'latitude': '${y['latitude']}',
      'longitude': '${y['longitude']}',
      'current': 'temperature_2m,wind_speed_10m',
    });
    final a = h['current'];
    return '${y['name']}: ${a['temperature_2m']}°C, '
        'rüzgar ${a['wind_speed_10m']} km/sa (kaynak: Open-Meteo)';
  } catch (_) {
    return 'Hava durumu alınamadı.';
  }
}

/// Bilgi sorusu gibi gorunuyorsa arama gerekir; Kai'ye yonelik sorularda gerekmez.
bool aramaGerekli(String metin) {
  final s = ' ${metin.replaceAll('İ', 'i').toLowerCase()} ';
  if (RegExp(r'\s(sen|seni|sana|senin|ben|bana|beni|canım|parametren|adın)[\s?,.]')
      .hasMatch(s)) {
    return false;
  }
  return RegExp(r'\s(ne zaman|kaç|kaçtır|kimdir|nedir|nerede|neresi|hangi|nüfusu|fiyatı)[\s?,.]')
      .hasMatch(s);
}

Future<dynamic> _json(String host, String yol, Map<String, String> p) async {
  final c = await http
      .get(Uri.https(host, yol, p))
      .timeout(const Duration(seconds: 10));
  return jsonDecode(utf8.decode(c.bodyBytes));
}
