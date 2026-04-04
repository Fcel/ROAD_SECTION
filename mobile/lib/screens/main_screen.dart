import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../app_state.dart';
import 'map_screen.dart';
import 'report_screen.dart';
import 'sections_screen.dart';

class MainScreen extends StatelessWidget {
  const MainScreen({super.key});

  static const _tabs = [
    _TabItem(Icons.map_rounded, 'Harita'),
    _TabItem(Icons.view_week_rounded, 'Kesitler'),
    _TabItem(Icons.bar_chart_rounded, 'Rapor'),
  ];

  static const _screens = [
    MapScreen(),
    SectionsScreen(),
    ReportScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final project = state.project!;

    return Scaffold(
      appBar: AppBar(
        title: Text(project.filename),
        actions: [
          IconButton(
            icon: const Icon(Icons.close_rounded),
            tooltip: 'Projeyi kapat',
            onPressed: () => _confirmClose(context),
          ),
        ],
      ),
      body: IndexedStack(
        index: state.selectedTabIndex,
        children: _screens,
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: state.selectedTabIndex,
        onTap: (i) => context.read<AppState>().setTabIndex(i),
        items: _tabs
            .map((t) => BottomNavigationBarItem(
                  icon: Icon(t.icon),
                  label: t.label,
                ))
            .toList(),
      ),
    );
  }

  Future<void> _confirmClose(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: const Color(0xFF161B22),
        title: const Text('Projeyi Kapat'),
        content: const Text(
          'Mevcut proje kapatılacak. Emin misiniz?',
          style: TextStyle(color: Color(0xFF8B949E)),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('İptal'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style:
                TextButton.styleFrom(foregroundColor: const Color(0xFFF85149)),
            child: const Text('Kapat'),
          ),
        ],
      ),
    );
    if (confirmed == true && context.mounted) {
      await context.read<AppState>().closeProject();
    }
  }
}

class _TabItem {
  final IconData icon;
  final String label;
  const _TabItem(this.icon, this.label);
}
