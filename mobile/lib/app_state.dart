import 'dart:io';

import 'package:flutter/foundation.dart';

import 'api_service.dart';
import 'models.dart';

class AppState extends ChangeNotifier {
  final _api = ApiService();

  // ─── Durum ───────────────────────────────────────────────────────────────
  ProjectSummary? project;
  SectionsResponse? sectionsResponse;
  AlignmentsResponse? alignmentsResponse;
  SectionDetail? currentDetail;

  double _selectedStation = 0.0;
  int selectedTabIndex = 0;
  bool isLoading = false;
  bool isDetailLoading = false;
  String? errorMessage;

  double get selectedStation => _selectedStation;

  List<SectionItem> get sections => sectionsResponse?.sections ?? [];
  double get totalCutVolume => sectionsResponse?.totalCutVolume ?? 0;
  double get totalFillVolume => sectionsResponse?.totalFillVolume ?? 0;

  bool get hasProject => project != null;

  // ─── Yükleme ─────────────────────────────────────────────────────────────

  Future<void> loadSample() async {
    await _load(() => _api.loadSample());
  }

  Future<void> uploadFile(File file) async {
    await _load(() => _api.uploadFile(file));
  }

  Future<void> _load(Future<ProjectSummary> Function() fn) async {
    isLoading = true;
    errorMessage = null;
    notifyListeners();

    try {
      final summary = await fn();
      project = summary;
      _selectedStation = summary.staStart;

      // Paralel yükleme
      final results = await Future.wait([
        _api.getSections(summary.sessionId),
        _api.getAlignments(summary.sessionId),
      ]);
      sectionsResponse = results[0] as SectionsResponse;
      alignmentsResponse = results[1] as AlignmentsResponse;

      // İlk kesit detayı
      await _fetchDetail(_selectedStation);
    } on ApiException catch (e) {
      errorMessage = e.message;
    } catch (e) {
      errorMessage = e.toString();
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  // ─── Kesit seçimi ─────────────────────────────────────────────────────────

  Future<void> selectStation(double station) async {
    _selectedStation = station;
    notifyListeners();
    await _fetchDetail(station);
  }

  Future<void> _fetchDetail(double station) async {
    if (project == null) return;
    isDetailLoading = true;
    notifyListeners();
    try {
      currentDetail =
          await _api.getSectionDetail(project!.sessionId, station);
    } catch (_) {
      currentDetail = null;
    } finally {
      isDetailLoading = false;
      notifyListeners();
    }
  }

  void navigateSection(int delta) {
    final idx = _nearestIndex();
    if (idx < 0) return;
    final newIdx = (idx + delta).clamp(0, sections.length - 1);
    selectStation(sections[newIdx].station);
  }

  int _nearestIndex() {
    if (sections.isEmpty) return -1;
    int best = 0;
    double bestDist = (_selectedStation - sections[0].station).abs();
    for (int i = 1; i < sections.length; i++) {
      final d = (_selectedStation - sections[i].station).abs();
      if (d < bestDist) {
        bestDist = d;
        best = i;
      }
    }
    return best;
  }

  // ─── Tab navigasyonu ──────────────────────────────────────────────────────

  void setTabIndex(int i) {
    selectedTabIndex = i;
    notifyListeners();
  }

  // ─── Proje kapat ─────────────────────────────────────────────────────────

  Future<void> closeProject() async {
    if (project != null) {
      try {
        await _api.deleteSession(project!.sessionId);
      } catch (_) {}
    }
    project = null;
    sectionsResponse = null;
    alignmentsResponse = null;
    currentDetail = null;
    selectedTabIndex = 0;
    notifyListeners();
  }
}
