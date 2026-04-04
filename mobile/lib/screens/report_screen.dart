import 'dart:io';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';

import '../app_state.dart';
import '../models.dart';

class ReportScreen extends StatelessWidget {
  const ReportScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final resp = state.sectionsResponse;
    final project = state.project;
    if (resp == null || project == null) return const SizedBox.shrink();

    return Column(
      children: [
        // ─── Özet kartlar ──────────────────────────────────────────────
        _SummaryCards(
          project: project,
          resp: resp,
        ),

        // ─── Dışa aktar ────────────────────────────────────────────────
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
          child: OutlinedButton.icon(
            onPressed: () => _exportCsv(context, project, resp.sections),
            icon: const Icon(Icons.download_rounded, size: 18),
            label: const Text('CSV Olarak Dışa Aktar'),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(42),
            ),
          ),
        ),

        // ─── Tablo başlığı ─────────────────────────────────────────────
        Container(
          color: const Color(0xFF161B22),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          child: const Row(
            children: [
              _ColHeader('Stasyon', flex: 2),
              _ColHeader('Yarma\n(m²)', flex: 2),
              _ColHeader('Dolgu\n(m²)', flex: 2),
              _ColHeader('Yarma\n(m³)', flex: 2),
              _ColHeader('Dolgu\n(m³)', flex: 2),
            ],
          ),
        ),
        const Divider(height: 1, color: Color(0xFF30363D)),

        // ─── Tablo satırları ───────────────────────────────────────────
        Expanded(
          child: ListView.separated(
            itemCount: resp.sections.length,
            separatorBuilder: (_, __) =>
                const Divider(height: 1, color: Color(0xFF21262D)),
            itemBuilder: (context, i) =>
                _SectionRow(section: resp.sections[i]),
          ),
        ),
      ],
    );
  }

  Future<void> _exportCsv(BuildContext context, ProjectSummary project,
      List<SectionItem> sections) async {
    final buf = StringBuffer();
    buf.writeln(
        'Stasyon,Stasyon_Etiketi,Yarma_Alan_m2,Dolgu_Alan_m2,Yarma_Hacim_m3,Dolgu_Hacim_m3');
    for (final s in sections) {
      buf.writeln(
          '${s.station},${s.stationLabel},${s.cutArea},${s.fillArea},${s.cutVolume},${s.fillVolume}');
    }

    try {
      final dir = await getTemporaryDirectory();
      final file = File(
          '${dir.path}/${project.filename.replaceAll('.xml', '')}_kesitler.csv');
      await file.writeAsString(buf.toString());
      await Share.shareXFiles([XFile(file.path)],
          subject: 'RoadSection Raporu - ${project.filename}');
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Dışa aktarma hatası: $e'),
          backgroundColor: const Color(0xFFF85149),
        ),
      );
    }
  }
}

// ─── Özet kartlar ─────────────────────────────────────────────────────────────

class _SummaryCards extends StatelessWidget {
  final ProjectSummary project;
  final SectionsResponse resp;
  const _SummaryCards({required this.project, required this.resp});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(12),
      child: Column(
        children: [
          Row(
            children: [
              _InfoCard(
                label: 'Güzergah Uzunluğu',
                value:
                    '${(project.alignmentLength / 1000).toStringAsFixed(3)} km',
                icon: Icons.straighten_rounded,
                color: const Color(0xFF4A9EFF),
              ),
              const SizedBox(width: 8),
              _InfoCard(
                label: 'Kesit Sayısı',
                value: '${project.totalSections}',
                icon: Icons.view_week_rounded,
                color: const Color(0xFF4A9EFF),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              _InfoCard(
                label: 'Toplam Yarma',
                value:
                    '${_formatVolume(resp.totalCutVolume)} m³',
                icon: Icons.arrow_downward_rounded,
                color: const Color(0xFFF85149),
              ),
              const SizedBox(width: 8),
              _InfoCard(
                label: 'Toplam Dolgu',
                value:
                    '${_formatVolume(resp.totalFillVolume)} m³',
                icon: Icons.arrow_upward_rounded,
                color: const Color(0xFF56D364),
              ),
            ],
          ),
        ],
      ),
    );
  }

  String _formatVolume(double v) {
    if (v >= 1000000) return '${(v / 1000000).toStringAsFixed(2)}M';
    if (v >= 1000) return '${(v / 1000).toStringAsFixed(1)}K';
    return v.toStringAsFixed(0);
  }
}

class _InfoCard extends StatelessWidget {
  final String label;
  final String value;
  final IconData icon;
  final Color color;

  const _InfoCard({
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: const Color(0xFF161B22),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: const Color(0xFF30363D)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: color, size: 14),
                const SizedBox(width: 4),
                Expanded(
                  child: Text(
                    label,
                    style: const TextStyle(
                        color: Color(0xFF8B949E), fontSize: 11),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              value,
              style: TextStyle(
                color: color,
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ─── Tablo ───────────────────────────────────────────────────────────────────

class _ColHeader extends StatelessWidget {
  final String text;
  final int flex;
  const _ColHeader(this.text, {required this.flex});

  @override
  Widget build(BuildContext context) {
    return Expanded(
      flex: flex,
      child: Text(
        text,
        textAlign: TextAlign.center,
        style: const TextStyle(
          color: Color(0xFF8B949E),
          fontSize: 10,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class _SectionRow extends StatelessWidget {
  final SectionItem section;
  const _SectionRow({required this.section});

  @override
  Widget build(BuildContext context) {
    final hasCut = section.cutArea > 0;
    final hasFill = section.fillArea > 0;

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      child: Row(
        children: [
          Expanded(
            flex: 2,
            child: Text(
              section.stationLabel,
              style: const TextStyle(
                color: Color(0xFF4A9EFF),
                fontSize: 12,
                fontWeight: FontWeight.w600,
              ),
              textAlign: TextAlign.center,
            ),
          ),
          _ValCell(
            section.cutArea.toStringAsFixed(1),
            hasCut ? const Color(0xFFF85149) : const Color(0xFF8B949E),
          ),
          _ValCell(
            section.fillArea.toStringAsFixed(1),
            hasFill ? const Color(0xFF56D364) : const Color(0xFF8B949E),
          ),
          _ValCell(
            section.cutVolume.toStringAsFixed(0),
            hasCut ? const Color(0xFFF85149) : const Color(0xFF8B949E),
          ),
          _ValCell(
            section.fillVolume.toStringAsFixed(0),
            hasFill ? const Color(0xFF56D364) : const Color(0xFF8B949E),
          ),
        ],
      ),
    );
  }
}

class _ValCell extends StatelessWidget {
  final String text;
  final Color color;
  const _ValCell(this.text, this.color);

  @override
  Widget build(BuildContext context) {
    return Expanded(
      flex: 2,
      child: Text(
        text,
        textAlign: TextAlign.center,
        style: TextStyle(color: color, fontSize: 12),
      ),
    );
  }
}
