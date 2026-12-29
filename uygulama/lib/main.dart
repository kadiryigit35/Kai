import 'package:flutter/material.dart';

import 'animasyon.dart';
import 'araclar.dart';
import 'yerel_araclar.dart';
import 'depo.dart';
import 'modeller.dart';
import 'motor.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Depo.yukle();
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  ThemeData tema(Color renk, Brightness b) => ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: renk, brightness: b),
        appBarTheme: const AppBarTheme(centerTitle: true),
      );

  @override
  Widget build(BuildContext context) => ValueListenableBuilder(
        valueListenable: Depo.renk,
        builder: (_, i, __) => MaterialApp(
          title: 'Kai',
          debugShowCheckedModeBanner: false,
          theme: tema(renkler[i], Brightness.light),
          darkTheme: tema(renkler[i], Brightness.dark),
          home: const Sohbet(),
        ),
      );
}

class Sohbet extends StatefulWidget {
  const Sohbet({super.key});

  @override
  State<Sohbet> createState() => _SohbetState();
}

class _SohbetState extends State<Sohbet> {
  final giris = TextEditingController();
  final motor = Motor();
  Konusma konusma = Konusma();
  bool yaziyor = false;
  bool arama = false;
  int uretimNo = 0; // durdurulan veya terk edilen uretimi ayirt eder

  // Islemse hesap makinesi, degilse (istege bagli arama ile) model.
  Stream<String> uret(String soru) async* {
    final sonuc = hesapla(soru) ?? await aracCalistir(soru);
    if (sonuc != null) {
      yield sonuc;
      return;
    }
    String? kaynak;
    if (arama || aramaGerekli(soru)) {
      try {
        kaynak = await webAra(soru);
      } catch (_) {
        yield 'Arama yapilamadi. ';
      }
    }
    yield* motor.uret(soru, kaynak: kaynak);
  }

  Future<void> gonder() async {
    final soru = giris.text.trim();
    if (soru.isEmpty || yaziyor) return;
    giris.clear();
    final no = ++uretimNo;
    final cevap = Mesaj('', false);
    setState(() {
      if (!Depo.konusmalar.contains(konusma)) {
        Depo.konusmalar.insert(0, konusma);
      }
      konusma.mesajlar.addAll([Mesaj(soru, true), cevap]);
      yaziyor = true;
    });
    await for (final parca in uret(soru)) {
      if (!mounted || no != uretimNo) break;
      setState(() => cevap.metin += parca);
    }
    if (mounted && no == uretimNo) setState(() => yaziyor = false);
    await Depo.kaydet();
  }

  void durdur() => setState(() {
        uretimNo++;
        yaziyor = false;
      });

  void ac(Konusma k) {
    durdur();
    setState(() => konusma = k);
  }

  void sil(Konusma k) {
    if (k == konusma) ac(Konusma());
    setState(() => Depo.konusmalar.remove(k));
    Depo.kaydet();
  }

  Future<void> modelSec() async {
    final m = await Navigator.push<Model>(
        context, MaterialPageRoute(builder: (_) => const Modeller()));
    if (m == null) return;
    await motor.yukle(m);
    if (mounted) setState(() {});
  }

  Widget yanPanel() => Drawer(
        child: SafeArea(
          child: Column(children: [
            Padding(
              padding: const EdgeInsets.all(12),
              child: FilledButton.icon(
                style: FilledButton.styleFrom(
                    minimumSize: const Size.fromHeight(48)),
                onPressed: () {
                  ac(Konusma());
                  Navigator.pop(context);
                },
                icon: const Icon(Icons.add),
                label: const Text('Yeni sohbet'),
              ),
            ),
            Expanded(
              child: ListView(children: [
                for (final k in Depo.konusmalar)
                  ListTile(
                    selected: k == konusma,
                    title: Text(k.baslik,
                        maxLines: 1, overflow: TextOverflow.ellipsis),
                    onTap: () {
                      ac(k);
                      Navigator.pop(context);
                    },
                    trailing: IconButton(
                        tooltip: 'Sil',
                        icon: const Icon(Icons.delete_outline),
                        onPressed: () => sil(k)),
                  ),
              ]),
            ),
            const Divider(),
            ListTile(
              leading: const Icon(Icons.settings_outlined),
              title: const Text('Ayarlar'),
              onTap: () {
                Navigator.pop(context);
                Navigator.push(context,
                    MaterialPageRoute(builder: (_) => const Ayarlar()));
              },
            ),
          ]),
        ),
      );

  Widget balon(Mesaj m) {
    final renk = Theme.of(context).colorScheme;
    return Align(
      alignment: m.benden ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 6),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        constraints: const BoxConstraints(maxWidth: 600),
        decoration: BoxDecoration(
          color: m.benden ? renk.primary : renk.surfaceContainerHigh,
          borderRadius: BorderRadius.circular(20),
        ),
        child: m.metin.isEmpty && yaziyor && m == konusma.mesajlar.last
            ? const Noktalar()
            : SelectableText(
                m.metin.isEmpty ? '…' : m.metin,
                style: TextStyle(
                    color: m.benden ? renk.onPrimary : renk.onSurface),
              ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final mesajlar = konusma.mesajlar;
    final renk = Theme.of(context).colorScheme;
    return Scaffold(
      drawer: yanPanel(),
      appBar: AppBar(
        title: ActionChip(
          avatar: const Icon(Icons.memory, size: 18),
          label: Text(motor.model?.ad ?? 'Model seç'),
          onPressed: modelSec,
        ),
        actions: [
          IconButton(
              tooltip: 'Yeni sohbet',
              icon: const Icon(Icons.edit_square),
              onPressed: () => ac(Konusma())),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 800),
            child: Column(children: [
              Expanded(
                child: mesajlar.isEmpty
                    ? Center(
                        child: Text('Merhaba, ben Kai',
                            style: Theme.of(context)
                                .textTheme
                                .headlineMedium
                                ?.copyWith(color: renk.primary)))
                    : ListView.builder(
                        reverse: true,
                        padding: const EdgeInsets.all(16),
                        itemCount: mesajlar.length,
                        itemBuilder: (_, i) {
                          final m = mesajlar[mesajlar.length - 1 - i];
                          return Giris(key: ObjectKey(m), child: balon(m));
                        },
                      ),
              ),
              Padding(
                padding: const EdgeInsets.all(12),
                child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
                  Expanded(
                    child: TextField(
                  controller: giris,
                  minLines: 1,
                  maxLines: 5,
                  textInputAction: TextInputAction.send,
                  onSubmitted: (_) => gonder(),
                  decoration: InputDecoration(
                    hintText: 'Mesaj yaz',
                    filled: true,
                    border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(28),
                        borderSide: BorderSide.none),
                    prefixIcon: IconButton(
                      tooltip: arama ? 'Arama: her soruda' : 'Arama: otomatik',
                      isSelected: arama,
                      icon: const Icon(Icons.public_off),
                      selectedIcon: Icon(Icons.public, color: renk.primary),
                      onPressed: () => setState(() => arama = !arama),
                    ),
                  ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  SizedBox.square(
                    dimension: 56,
                    child: FloatingActionButton(
                      heroTag: null,
                      tooltip: yaziyor ? 'Durdur' : 'Gönder',
                      elevation: 1,
                      shape: const CircleBorder(),
                      backgroundColor: renk.primary,
                      foregroundColor: renk.onPrimary,
                      onPressed: yaziyor ? durdur : gonder,
                      child: Icon(yaziyor ? Icons.stop : Icons.send_rounded),
                    ),
                  ),
                ]),
              ),
            ]),
          ),
        ),
      ),
    );
  }
}

class Ayarlar extends StatelessWidget {
  const Ayarlar({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Ayarlar')),
        body: ValueListenableBuilder(
          valueListenable: Depo.renk,
          builder: (context, secili, _) => ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text('Vurgu rengi',
                  style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 16),
              Wrap(spacing: 16, runSpacing: 16, children: [
                for (var i = 0; i < renkler.length; i++)
                  InkWell(
                    customBorder: const CircleBorder(),
                    onTap: () {
                      Depo.renk.value = i;
                      Depo.kaydet();
                    },
                    child: CircleAvatar(
                      radius: 22,
                      backgroundColor: renkler[i],
                      child: secili == i
                          ? const Icon(Icons.check, color: Colors.white)
                          : null,
                    ),
                  ),
              ]),
            ],
          ),
        ),
      );
}

class Modeller extends StatefulWidget {
  const Modeller({super.key});

  @override
  State<Modeller> createState() => _ModellerState();
}

class _ModellerState extends State<Modeller> {
  final liste = listeyiAl();
  final ilerleme = <String, double>{};
  final inenler = <String>{};

  @override
  void initState() {
    super.initState();
    liste.then((modeller) async {
      for (final m in modeller) {
        if (await (await m.dosya()).exists()) inenler.add(m.ad);
      }
      if (mounted) setState(() {});
    }).ignore();
  }

  Future<void> indir(Model m) async {
    setState(() => ilerleme[m.ad] = 0);
    try {
      await m.indir((o) {
        if (mounted) setState(() => ilerleme[m.ad] = o);
      });
      inenler.add(m.ad);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('$e')));
      }
    }
    if (mounted) setState(() => ilerleme.remove(m.ad));
  }

  Future<void> sil(Model m) async {
    await (await m.dosya()).delete();
    setState(() => inenler.remove(m.ad));
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Modeller')),
        body: FutureBuilder<List<Model>>(
          future: liste,
          builder: (context, s) {
            if (s.hasError) {
              return const Center(child: Text('Model listesi alınamadı'));
            }
            if (!s.hasData) {
              return const Center(child: CircularProgressIndicator());
            }
            return ListView(padding: const EdgeInsets.all(12), children: [
              for (final m in s.data!)
                Card(
                  child: ListTile(
                    title: Text(m.ad),
                    subtitle: ilerleme.containsKey(m.ad)
                        ? LinearProgressIndicator(value: ilerleme[m.ad])
                        : Text('${m.boyutMb} MB'),
                    onTap: inenler.contains(m.ad)
                        ? () => Navigator.pop(context, m)
                        : null,
                    trailing: inenler.contains(m.ad)
                        ? IconButton(
                            icon: const Icon(Icons.delete_outline),
                            onPressed: () => sil(m))
                        : IconButton(
                            icon: const Icon(Icons.download),
                            onPressed: ilerleme.containsKey(m.ad)
                                ? null
                                : () => indir(m)),
                  ),
                ),
            ]);
          },
        ),
      );
}
