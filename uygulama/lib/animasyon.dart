import 'dart:math';

import 'package:flutter/material.dart';

/// Yeni mesaj alttan kayarak ve belirerek gelir.
class Giris extends StatelessWidget {
  const Giris({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: const Duration(milliseconds: 280),
        curve: Curves.easeOutCubic,
        child: child,
        builder: (_, v, c) => Opacity(
          opacity: v,
          child: Transform.translate(offset: Offset(0, 16 * (1 - v)), child: c),
        ),
      );
}

/// Cevap beklenirken zıplayan uc nokta.
class Noktalar extends StatefulWidget {
  const Noktalar({super.key});

  @override
  State<Noktalar> createState() => _NoktalarState();
}

class _NoktalarState extends State<Noktalar>
    with SingleTickerProviderStateMixin {
  late final c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 900))
    ..repeat();

  @override
  void dispose() {
    c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: c,
        builder: (context, _) => Row(mainAxisSize: MainAxisSize.min, children: [
          for (var i = 0; i < 3; i++)
            Transform.translate(
              offset: Offset(0, -4 * max(0, sin((c.value - i * 0.15) * 2 * pi))),
              child: Padding(
                padding: const EdgeInsets.all(2),
                child: Icon(Icons.circle,
                    size: 8, color: Theme.of(context).colorScheme.primary),
              ),
            ),
        ]),
      );
}
