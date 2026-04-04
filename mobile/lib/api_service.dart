import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'config.dart';
import 'models.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;
  const ApiException(this.message, [this.statusCode]);

  @override
  String toString() => 'ApiException($statusCode): $message';
}

class ApiService {
  static final ApiService _instance = ApiService._internal();
  factory ApiService() => _instance;
  ApiService._internal();

  static const Duration _timeout = Duration(seconds: 30);

  Uri _url(String path) => Uri.parse('$kApiBaseUrl$path');

  Future<Map<String, dynamic>> _get(String path) async {
    final response =
        await http.get(_url(path)).timeout(_timeout);
    return _handle(response);
  }

  Map<String, dynamic> _handle(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return json.decode(utf8.decode(response.bodyBytes))
          as Map<String, dynamic>;
    }
    String message;
    try {
      final body = json.decode(response.body) as Map<String, dynamic>;
      message = body['detail']?.toString() ?? response.body;
    } catch (_) {
      message = response.body;
    }
    throw ApiException(message, response.statusCode);
  }

  // ─── Proje yükle ─────────────────────────────────────────────────────────

  /// LandXML dosyasından proje yükle
  Future<ProjectSummary> uploadFile(File file) async {
    final request = http.MultipartRequest('POST', _url('/api/upload'))
      ..files.add(await http.MultipartFile.fromPath('file', file.path));
    final streamed = await request.send().timeout(_timeout);
    final response = await http.Response.fromStream(streamed);
    return ProjectSummary.fromJson(_handle(response));
  }

  /// Yerleşik örnek veriyi yükle
  Future<ProjectSummary> loadSample() async {
    final body = await _get('/api/sample');
    return ProjectSummary.fromJson(body);
  }

  // ─── Harita ──────────────────────────────────────────────────────────────

  Future<AlignmentsResponse> getAlignments(String sessionId) async {
    final body = await _get('/api/alignments/$sessionId');
    return AlignmentsResponse.fromJson(body);
  }

  // ─── Kesitler ────────────────────────────────────────────────────────────

  Future<SectionsResponse> getSections(String sessionId) async {
    final body = await _get('/api/sections/$sessionId');
    return SectionsResponse.fromJson(body);
  }

  Future<SectionDetail> getSectionDetail(
      String sessionId, double station) async {
    final body = await _get('/api/section/$sessionId/$station');
    return SectionDetail.fromJson(body);
  }

  // ─── Temizlik ────────────────────────────────────────────────────────────

  Future<void> deleteSession(String sessionId) async {
    await http
        .delete(_url('/api/session/$sessionId'))
        .timeout(_timeout);
  }

  Future<bool> checkHealth() async {
    try {
      final resp = await http.get(_url('/health')).timeout(
            const Duration(seconds: 5),
          );
      return resp.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
