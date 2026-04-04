import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../app_state.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();

    return Scaffold(
      body: SafeArea(
        child: state.isLoading
            ? const _LoadingView()
            : _IdleView(error: state.errorMessage),
      ),
    );
  }
}

// ─── Yükleme ─────────────────────────────────────────────────────────────────

class _LoadingView extends StatelessWidget {
  const _LoadingView();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          CircularProgressIndicator(),
          SizedBox(height: 20),
          Text(
            'Veri işleniyor…',
            style: TextStyle(color: Color(0xFF8B949E)),
          ),
        ],
      ),
    );
  }
}

// ─── Ana görünüm ──────────────────────────────────────────────────────────────

class _IdleView extends StatelessWidget {
  final String? error;
  const _IdleView({this.error});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 28.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Spacer(flex: 2),
          // Logo / başlık
          Column(
            children: [
              Container(
                width: 80,
                height: 80,
                decoration: BoxDecoration(
                  color: const Color(0xFF161B22),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(
                    color: const Color(0xFF30363D),
                    width: 1.5,
                  ),
                ),
                child: const Icon(
                  Icons.route_rounded,
                  size: 44,
                  color: Color(0xFF4A9EFF),
                ),
              ),
              const SizedBox(height: 20),
              Text(
                'RoadSection',
                style: theme.textTheme.headlineMedium?.copyWith(
                  color: const Color(0xFFE6EDF3),
                  fontWeight: FontWeight.bold,
                  letterSpacing: -0.5,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Güzergah & Hafriyat Analizi',
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: const Color(0xFF8B949E),
                ),
              ),
            ],
          ),
          const Spacer(flex: 2),

          // Hata mesajı
          if (error != null)
            Container(
              margin: const EdgeInsets.only(bottom: 16),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFF3D1C1C),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFF85149)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.error_outline,
                      color: Color(0xFFF85149), size: 18),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      error!,
                      style: const TextStyle(
                          color: Color(0xFFF85149), fontSize: 13),
                    ),
                  ),
                ],
              ),
            ),

          // Dosya yükle
          ElevatedButton.icon(
            onPressed: () => _pickFile(context),
            icon: const Icon(Icons.upload_file_rounded),
            label: const Text('LandXML Dosyası Yükle'),
          ),
          const SizedBox(height: 12),

          // Örnek veri
          OutlinedButton.icon(
            onPressed: () => context.read<AppState>().loadSample(),
            icon: const Icon(Icons.play_circle_outline_rounded),
            label: const Text('Örnek Veri ile Dene'),
          ),
          const Spacer(flex: 1),

          // Alt bilgi
          Center(
            child: Text(
              'Civil 3D · Netcad · OpenRoads',
              style: theme.textTheme.bodySmall
                  ?.copyWith(fontSize: 11, letterSpacing: 0.5),
            ),
          ),
          const SizedBox(height: 16),
        ],
      ),
    );
  }

  Future<void> _pickFile(BuildContext context) async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['xml', 'landxml'],
    );
    if (result == null || result.files.single.path == null) return;
    if (!context.mounted) return;
    final file = File(result.files.single.path!);
    await context.read<AppState>().uploadFile(file);
  }
}
