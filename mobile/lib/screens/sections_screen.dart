import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../app_state.dart';
import '../models.dart';
import '../widgets/section_chart.dart';

class SectionsScreen extends StatelessWidget {
  const SectionsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final project = state.project;
    if (project == null) return const SizedBox.shrink();

    return Column(
      children: [
        // ─── Stasyon seçici ──────────────────────────────────────────────
        _StationHeader(state: state, project: project),

        // ─── Grafik ──────────────────────────────────────────────────────
        Expanded(
          flex: 5,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(4, 0, 4, 4),
            child: _ChartArea(state: state),
          ),
        ),

        // ─── Metrikler ───────────────────────────────────────────────────
        _MetricsRow(state: state),

        const SizedBox(height: 8),
      ],
    );
  }
}

// ─── Stasyon seçici ───────────────────────────────────────────────────────────

class _StationHeader extends StatelessWidget {
  final AppState state;
  final ProjectSummary project;
  const _StationHeader({required this.state, required this.project});

  @override
  Widget build(BuildContext context) {
    final sections = state.sections;
    if (sections.isEmpty) return const SizedBox.shrink();

    final idx = _nearestIndex(sections, state.selectedStation);

    return Container(
      color: const Color(0xFF161B22),
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 6),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Stasyon etiketi + ok tuşları
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              IconButton(
                icon: const Icon(Icons.chevron_left_rounded),
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(minWidth: 36, minHeight: 36),
                onPressed: idx > 0
                    ? () => context.read<AppState>().navigateSection(-1)
                    : null,
              ),
              Column(
                children: [
                  Text(
                    sections[idx].stationLabel,
                    style: const TextStyle(
                      color: Color(0xFF4A9EFF),
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 1,
                    ),
                  ),
                  Text(
                    '${idx + 1} / ${sections.length}',
                    style: const TextStyle(
                        color: Color(0xFF8B949E), fontSize: 11),
                  ),
                ],
              ),
              IconButton(
                icon: const Icon(Icons.chevron_right_rounded),
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(minWidth: 36, minHeight: 36),
                onPressed: idx < sections.length - 1
                    ? () => context.read<AppState>().navigateSection(1)
                    : null,
              ),
            ],
          ),

          // Kaydırma çubuğu
          SliderTheme(
            data: SliderTheme.of(context).copyWith(
              trackHeight: 3,
              thumbShape:
                  const RoundSliderThumbShape(enabledThumbRadius: 7),
              overlayShape:
                  const RoundSliderOverlayShape(overlayRadius: 14),
              activeTrackColor: const Color(0xFF4A9EFF),
              inactiveTrackColor: const Color(0xFF30363D),
              thumbColor: const Color(0xFF4A9EFF),
              overlayColor: const Color(0x334A9EFF),
            ),
            child: Slider(
              min: 0,
              max: (sections.length - 1).toDouble(),
              value: idx.toDouble(),
              divisions: sections.length - 1,
              onChanged: (v) {
                final i = v.round().clamp(0, sections.length - 1);
                context.read<AppState>().selectStation(sections[i].station);
              },
            ),
          ),
        ],
      ),
    );
  }

  int _nearestIndex(List<SectionItem> sections, double station) {
    int best = 0;
    double bestDist = (station - sections[0].station).abs();
    for (int i = 1; i < sections.length; i++) {
      final d = (station - sections[i].station).abs();
      if (d < bestDist) {
        bestDist = d;
        best = i;
      }
    }
    return best;
  }
}

// ─── Grafik alanı ─────────────────────────────────────────────────────────────

class _ChartArea extends StatelessWidget {
  final AppState state;
  const _ChartArea({required this.state});

  @override
  Widget build(BuildContext context) {
    if (state.isDetailLoading) {
      return const Center(
        child: CircularProgressIndicator(strokeWidth: 2),
      );
    }
    final detail = state.currentDetail;
    if (detail == null) {
      return const Center(
        child: Text(
          'Kesit yüklenemedi',
          style: TextStyle(color: Color(0xFF8B949E)),
        ),
      );
    }
    return SectionChart(detail: detail);
  }
}

// ─── Metrik kartlar ───────────────────────────────────────────────────────────

class _MetricsRow extends StatelessWidget {
  final AppState state;
  const _MetricsRow({required this.state});

  @override
  Widget build(BuildContext context) {
    final detail = state.currentDetail;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: Row(
        children: [
          _MetricCard(
            label: 'Yarma',
            value: detail != null ? '${detail.cutArea.toStringAsFixed(2)} m²' : '–',
            color: const Color(0xFFF85149),
            icon: Icons.arrow_downward_rounded,
          ),
          const SizedBox(width: 8),
          _MetricCard(
            label: 'Dolgu',
            value:
                detail != null ? '${detail.fillArea.toStringAsFixed(2)} m²' : '–',
            color: const Color(0xFF56D364),
            icon: Icons.arrow_upward_rounded,
          ),
        ],
      ),
    );
  }
}

class _MetricCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  final IconData icon;

  const _MetricCard({
    required this.label,
    required this.value,
    required this.color,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 12),
        decoration: BoxDecoration(
          color: const Color(0xFF161B22),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: const Color(0xFF30363D)),
        ),
        child: Row(
          children: [
            Icon(icon, color: color, size: 18),
            const SizedBox(width: 8),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(
                      color: Color(0xFF8B949E), fontSize: 11),
                ),
                Text(
                  value,
                  style: TextStyle(
                    color: color,
                    fontSize: 15,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
