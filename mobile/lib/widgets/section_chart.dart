import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models.dart';

/// Enkesit grafiği - OG ve EW yüzeylerini çizer,
/// yarma (kırmızı) ve dolgu (yeşil) alanlarını renklendirir.
class SectionChart extends StatelessWidget {
  final SectionDetail detail;

  const SectionChart({super.key, required this.detail});

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      painter: _SectionPainter(detail: detail),
      child: const SizedBox.expand(),
    );
  }
}

// ─── Painter ─────────────────────────────────────────────────────────────────

class _SectionPainter extends CustomPainter {
  final SectionDetail detail;

  _SectionPainter({required this.detail});

  // Renkler
  static const Color _bg = Color(0xFF0D1117);
  static const Color _gridColor = Color(0xFF21262D);
  static const Color _axisColor = Color(0xFF30363D);
  static const Color _labelColor = Color(0xFF8B949E);
  static const Color _ogColor = Color(0xFF8B949E);
  static const Color _ewColor = Color(0xFFF0C040);
  static const Color _cutFill = Color(0x55F85149);
  static const Color _cutStroke = Color(0xFFF85149);
  static const Color _fillFill = Color(0x5556D364);
  static const Color _fillStroke = Color(0xFF56D364);
  static const Color _centerlineColor = Color(0xFF4A9EFF);

  // Kenar boşlukları
  static const double _left = 52.0;
  static const double _right = 12.0;
  static const double _top = 12.0;
  static const double _bottom = 36.0;

  @override
  void paint(Canvas canvas, Size size) {
    final og = detail.og;
    final ew = detail.ew;
    if (og == null && ew == null) {
      _drawEmpty(canvas, size);
      return;
    }

    final allPts = [
      ...?og?.points,
      ...?ew?.points,
      ...?detail.asbuilt?.points,
    ];
    if (allPts.isEmpty) {
      _drawEmpty(canvas, size);
      return;
    }

    // Veri aralığı
    double minOff = double.infinity, maxOff = double.negativeInfinity;
    double minElev = double.infinity, maxElev = double.negativeInfinity;
    for (final p in allPts) {
      if (p.offset < minOff) minOff = p.offset;
      if (p.offset > maxOff) maxOff = p.offset;
      if (p.elevation < minElev) minElev = p.elevation;
      if (p.elevation > maxElev) maxElev = p.elevation;
    }
    // Kenar boşluğu ekle
    final offRange = (maxOff - minOff).clamp(1.0, double.infinity);
    final elevRange = (maxElev - minElev).clamp(1.0, double.infinity);
    minOff -= offRange * 0.02;
    maxOff += offRange * 0.02;
    minElev -= elevRange * 0.08;
    maxElev += elevRange * 0.15;

    final chartW = size.width - _left - _right;
    final chartH = size.height - _top - _bottom;

    // Koordinat dönüşümü
    Offset toC(double off, double elev) => Offset(
          _left + (off - minOff) / (maxOff - minOff) * chartW,
          _top + (1 - (elev - minElev) / (maxElev - minElev)) * chartH,
        );

    // ── Arka plan ──
    canvas.drawRect(
      Rect.fromLTWH(0, 0, size.width, size.height),
      Paint()..color = _bg,
    );
    canvas.drawRect(
      Rect.fromLTWH(_left, _top, chartW, chartH),
      Paint()..color = const Color(0xFF0D1117),
    );

    // ── Grid ──
    _drawGrid(canvas, size, chartW, chartH, minOff, maxOff, minElev, maxElev, toC);

    // ── Merkez çizgisi ──
    final cx = _left + (-minOff) / (maxOff - minOff) * chartW;
    if (cx >= _left && cx <= _left + chartW) {
      canvas.drawLine(
        Offset(cx, _top),
        Offset(cx, _top + chartH),
        Paint()
          ..color = _centerlineColor.withAlpha(100)
          ..strokeWidth = 1
          ..style = PaintingStyle.stroke,
      );
    }

    // ── Yüzey noktalarını hazırla ──
    final ogSorted = og != null
        ? (List<SurfacePoint>.from(og.points)
          ..sort((a, b) => a.offset.compareTo(b.offset)))
        : <SurfacePoint>[];
    final ewSorted = ew != null
        ? (List<SurfacePoint>.from(ew.points)
          ..sort((a, b) => a.offset.compareTo(b.offset)))
        : <SurfacePoint>[];

    // ── Yarma / dolgu dolgu alanları ──
    if (ogSorted.isNotEmpty && ewSorted.isNotEmpty) {
      _drawCutFillAreas(canvas, ogSorted, ewSorted, toC);
    }

    // ── OG çizgisi ──
    if (ogSorted.isNotEmpty) {
      _drawSurface(canvas, ogSorted, toC, _ogColor, 1.8);
    }

    // ── EW çizgisi ──
    if (ewSorted.isNotEmpty) {
      _drawSurface(canvas, ewSorted, toC, _ewColor, 2.0);
    }

    // ── As-built çizgisi ──
    if (detail.asbuilt != null) {
      final asSorted = List<SurfacePoint>.from(detail.asbuilt!.points)
        ..sort((a, b) => a.offset.compareTo(b.offset));
      _drawSurface(canvas, asSorted, toC, const Color(0xFFF0883E), 1.5,
          dashed: true);
    }

    // ── Eksenler ──
    _drawAxes(canvas, size, chartW, chartH, minOff, maxOff, minElev, maxElev, toC);

    // ── Legend ──
    _drawLegend(canvas, size, ogSorted.isNotEmpty, ewSorted.isNotEmpty,
        detail.asbuilt != null);
  }

  // ─── Yardımcı çizim fonksiyonları ────────────────────────────────────────

  void _drawGrid(Canvas canvas, Size size, double chartW, double chartH,
      double minOff, double maxOff, double minElev, double maxElev,
      Offset Function(double, double) toC) {
    final paint = Paint()
      ..color = _gridColor
      ..strokeWidth = 0.5;

    final offStep = _niceStep((maxOff - minOff) / 5);
    final elevStep = _niceStep((maxElev - minElev) / 4);

    // Dikey grid
    var off = (minOff / offStep).ceil() * offStep;
    while (off <= maxOff) {
      final x = _left + (off - minOff) / (maxOff - minOff) * chartW;
      if (x >= _left && x <= _left + chartW) {
        canvas.drawLine(Offset(x, _top), Offset(x, _top + chartH), paint);
      }
      off += offStep;
    }

    // Yatay grid
    var elev = (minElev / elevStep).ceil() * elevStep;
    while (elev <= maxElev) {
      final y = _top + (1 - (elev - minElev) / (maxElev - minElev)) * chartH;
      if (y >= _top && y <= _top + chartH) {
        canvas.drawLine(Offset(_left, y), Offset(_left + chartW, y), paint);
      }
      elev += elevStep;
    }
  }

  void _drawAxes(
      Canvas canvas,
      Size size,
      double chartW,
      double chartH,
      double minOff,
      double maxOff,
      double minElev,
      double maxElev,
      Offset Function(double, double) toC) {
    final axisPaint = Paint()
      ..color = _axisColor
      ..strokeWidth = 1;
    final tp = TextPainter(textDirection: TextDirection.ltr);

    // Eksen çizgileri
    canvas.drawLine(
        Offset(_left, _top), Offset(_left, _top + chartH), axisPaint);
    canvas.drawLine(Offset(_left, _top + chartH),
        Offset(_left + chartW, _top + chartH), axisPaint);

    // X ekseni etiketleri (offset)
    final offStep = _niceStep((maxOff - minOff) / 5);
    var off = (minOff / offStep).ceil() * offStep;
    while (off <= maxOff) {
      final x = _left + (off - minOff) / (maxOff - minOff) * chartW;
      if (x >= _left && x <= _left + chartW) {
        tp.text = TextSpan(
          text: off.toStringAsFixed(0),
          style: const TextStyle(color: _labelColor, fontSize: 9),
        );
        tp.layout();
        tp.paint(canvas,
            Offset(x - tp.width / 2, _top + chartH + 4));
      }
      off += offStep;
    }

    // Y ekseni etiketleri (kot)
    final elevStep = _niceStep((maxElev - minElev) / 4);
    var elev = (minElev / elevStep).ceil() * elevStep;
    while (elev <= maxElev) {
      final y = _top + (1 - (elev - minElev) / (maxElev - minElev)) * chartH;
      if (y >= _top && y <= _top + chartH) {
        tp.text = TextSpan(
          text: elev.toStringAsFixed(1),
          style: const TextStyle(color: _labelColor, fontSize: 9),
        );
        tp.layout();
        tp.paint(canvas, Offset(_left - tp.width - 4, y - tp.height / 2));
      }
      elev += elevStep;
    }
  }

  void _drawSurface(
    Canvas canvas,
    List<SurfacePoint> pts,
    Offset Function(double, double) toC,
    Color color,
    double width, {
    bool dashed = false,
  }) {
    if (pts.length < 2) return;
    final paint = Paint()
      ..color = color
      ..strokeWidth = width
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    if (dashed) {
      for (int i = 0; i < pts.length - 1; i++) {
        if (i % 2 == 0) {
          canvas.drawLine(
            toC(pts[i].offset, pts[i].elevation),
            toC(pts[i + 1].offset, pts[i + 1].elevation),
            paint,
          );
        }
      }
      return;
    }

    final path = Path()
      ..moveTo(toC(pts[0].offset, pts[0].elevation).dx,
          toC(pts[0].offset, pts[0].elevation).dy);
    for (int i = 1; i < pts.length; i++) {
      final c = toC(pts[i].offset, pts[i].elevation);
      path.lineTo(c.dx, c.dy);
    }
    canvas.drawPath(path, paint);
  }

  void _drawCutFillAreas(
    Canvas canvas,
    List<SurfacePoint> og,
    List<SurfacePoint> ew,
    Offset Function(double, double) toC,
  ) {
    // Tüm offsetleri birleştir ve sırala
    final offsets = {
      for (final p in og) p.offset,
      for (final p in ew) p.offset,
    }.toList()
      ..sort();

    if (offsets.length < 2) return;

    // Interpolasyon yardımcısı
    double interp(List<SurfacePoint> pts, double off) {
      if (pts.isEmpty) return 0;
      if (off <= pts.first.offset) return pts.first.elevation;
      if (off >= pts.last.offset) return pts.last.elevation;
      for (int i = 0; i < pts.length - 1; i++) {
        if (pts[i].offset <= off && off <= pts[i + 1].offset) {
          final t =
              (off - pts[i].offset) / (pts[i + 1].offset - pts[i].offset);
          return pts[i].elevation + t * (pts[i + 1].elevation - pts[i].elevation);
        }
      }
      return pts.last.elevation;
    }

    final cutPath = Path();
    final fillPath = Path();
    bool cutStarted = false, fillStarted = false;

    // Kesişim noktası hesapla
    double? crossOffset(double o1, double o2, double og1, double og2,
        double ew1, double ew2) {
      final d1 = ew1 - og1; // + dolgu, - yarma
      final d2 = ew2 - og2;
      if (d1.sign == d2.sign) return null;
      final t = d1.abs() / (d1.abs() + d2.abs());
      return o1 + t * (o2 - o1);
    }

    for (int i = 0; i < offsets.length - 1; i++) {
      final o1 = offsets[i];
      final o2 = offsets[i + 1];
      final og1 = interp(og, o1);
      final og2 = interp(og, o2);
      final ew1 = interp(ew, o1);
      final ew2 = interp(ew, o2);
      final d1 = ew1 - og1;
      final d2 = ew2 - og2;

      final crossOff = crossOffset(o1, o2, og1, og2, ew1, ew2);

      void addSegment(Path path, bool isStart, double startOff,
          double endOff, double ogS, double ogE, double ewS, double ewE) {
        final c1 = toC(startOff, ewS);
        final c2 = toC(endOff, ewE);
        final c3 = toC(endOff, ogE);
        final c4 = toC(startOff, ogS);
        if (!isStart) {
          path.moveTo(c4.dx, c4.dy);
        }
        path.lineTo(c1.dx, c1.dy);
        path.lineTo(c2.dx, c2.dy);
        path.lineTo(c3.dx, c3.dy);
        path.close();
      }

      if (crossOff == null) {
        // Tüm segment aynı tip
        if (d1 < 0) {
          // Yarma
          addSegment(cutPath, !cutStarted, o1, o2, og1, og2, ew1, ew2);
          cutStarted = true;
        } else if (d1 > 0) {
          // Dolgu
          addSegment(fillPath, !fillStarted, o1, o2, og1, og2, ew1, ew2);
          fillStarted = true;
        }
      } else {
        // Kesişim var
        final ogC = interp(og, crossOff);
        final ewC = interp(ew, crossOff);
        final midElev = (ogC + ewC) / 2;

        if (d1 < 0) {
          // Önce yarma, sonra dolgu
          addSegment(
              cutPath, !cutStarted, o1, crossOff, og1, midElev, ew1, midElev);
          cutStarted = true;
          addSegment(
              fillPath, !fillStarted, crossOff, o2, midElev, og2, midElev, ew2);
          fillStarted = true;
        } else {
          // Önce dolgu, sonra yarma
          addSegment(fillPath, !fillStarted, o1, crossOff, og1, midElev, ew1,
              midElev);
          fillStarted = true;
          addSegment(cutPath, !cutStarted, crossOff, o2, midElev, og2,
              midElev, ew2);
          cutStarted = true;
        }
      }
    }

    // Alan doldur
    if (cutStarted) {
      canvas.drawPath(
          cutPath, Paint()..color = _cutFill..style = PaintingStyle.fill);
    }
    if (fillStarted) {
      canvas.drawPath(
          fillPath, Paint()..color = _fillFill..style = PaintingStyle.fill);
    }
  }

  void _drawLegend(Canvas canvas, Size size, bool hasOg, bool hasEw,
      bool hasAsbuilt) {
    const items = [
      _LegendItem('OG (Arazi)', _ogColor, false),
      _LegendItem('EW (Formasyon)', _ewColor, false),
      _LegendItem('Yarma', _cutFill, true),
      _LegendItem('Dolgu', _fillFill, true),
    ];

    const itemW = 80.0;
    final totalW = items.length * itemW;
    double x = (size.width - totalW) / 2;
    const y = 4.0;

    final tp = TextPainter(textDirection: TextDirection.ltr);

    for (final item in items) {
      // Renk kutusu/çizgisi
      if (item.isArea) {
        canvas.drawRect(
          Rect.fromLTWH(x, y + 3, 12, 8),
          Paint()..color = item.color..style = PaintingStyle.fill,
        );
      } else {
        canvas.drawLine(
          Offset(x, y + 7),
          Offset(x + 12, y + 7),
          Paint()..color = item.color..strokeWidth = 2,
        );
      }
      tp.text = TextSpan(
        text: item.label,
        style: const TextStyle(color: _labelColor, fontSize: 9),
      );
      tp.layout();
      tp.paint(canvas, Offset(x + 14, y + 1));
      x += itemW;
    }
  }

  void _drawEmpty(Canvas canvas, Size size) {
    canvas.drawRect(
      Rect.fromLTWH(0, 0, size.width, size.height),
      Paint()..color = _bg,
    );
    final tp = TextPainter(
      textDirection: TextDirection.ltr,
      text: const TextSpan(
        text: 'Yüzey verisi yok',
        style: TextStyle(color: _labelColor, fontSize: 13),
      ),
    )..layout();
    tp.paint(
        canvas,
        Offset(
          (size.width - tp.width) / 2,
          (size.height - tp.height) / 2,
        ));
  }

  double _niceStep(double rough) {
    if (rough <= 0) return 1;
    final magnitude = math.pow(10, (math.log(rough) / math.ln10).floor());
    final normalized = rough / magnitude;
    final nice = normalized < 1.5
        ? 1
        : normalized < 3
            ? 2
            : normalized < 7
                ? 5
                : 10;
    return nice * magnitude.toDouble();
  }

  @override
  bool shouldRepaint(_SectionPainter oldDelegate) =>
      oldDelegate.detail != detail;
}

class _LegendItem {
  final String label;
  final Color color;
  final bool isArea;
  const _LegendItem(this.label, this.color, this.isArea);
}
