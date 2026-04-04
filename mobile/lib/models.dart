import 'package:latlong2/latlong.dart';

// ─── Proje Özeti ─────────────────────────────────────────────────────────────

class ProjectSummary {
  final String sessionId;
  final String filename;
  final double alignmentLength;
  final int totalSections;
  final List<String> surfacesFound;
  final double staStart;
  final double staEnd;

  const ProjectSummary({
    required this.sessionId,
    required this.filename,
    required this.alignmentLength,
    required this.totalSections,
    required this.surfacesFound,
    required this.staStart,
    required this.staEnd,
  });

  factory ProjectSummary.fromJson(Map<String, dynamic> j) => ProjectSummary(
        sessionId: j['session_id'] as String,
        filename: j['filename'] as String,
        alignmentLength: (j['alignment_length'] as num).toDouble(),
        totalSections: (j['total_sections'] as num).toInt(),
        surfacesFound: List<String>.from(j['surfaces_found'] as List),
        staStart: (j['sta_start'] as num).toDouble(),
        staEnd: (j['sta_end'] as num).toDouble(),
      );
}

// ─── Kesit Listesi ───────────────────────────────────────────────────────────

class SectionItem {
  final double station;
  final String stationLabel;
  final double cutArea;
  final double fillArea;
  final double cutVolume;
  final double fillVolume;

  const SectionItem({
    required this.station,
    required this.stationLabel,
    required this.cutArea,
    required this.fillArea,
    required this.cutVolume,
    required this.fillVolume,
  });

  factory SectionItem.fromJson(Map<String, dynamic> j) => SectionItem(
        station: (j['station'] as num).toDouble(),
        stationLabel: j['station_label'] as String,
        cutArea: (j['cut_area'] as num).toDouble(),
        fillArea: (j['fill_area'] as num).toDouble(),
        cutVolume: (j['cut_volume'] as num?)?.toDouble() ?? 0.0,
        fillVolume: (j['fill_volume'] as num?)?.toDouble() ?? 0.0,
      );
}

class SectionsResponse {
  final List<SectionItem> sections;
  final double totalCutVolume;
  final double totalFillVolume;

  const SectionsResponse({
    required this.sections,
    required this.totalCutVolume,
    required this.totalFillVolume,
  });

  factory SectionsResponse.fromJson(Map<String, dynamic> j) => SectionsResponse(
        sections: (j['sections'] as List)
            .map((e) => SectionItem.fromJson(e as Map<String, dynamic>))
            .toList(),
        totalCutVolume: (j['total_cut_volume'] as num).toDouble(),
        totalFillVolume: (j['total_fill_volume'] as num).toDouble(),
      );
}

// ─── Kesit Detayı ────────────────────────────────────────────────────────────

class SurfacePoint {
  final double offset;
  final double elevation;
  const SurfacePoint({required this.offset, required this.elevation});

  factory SurfacePoint.fromJson(Map<String, dynamic> j) => SurfacePoint(
        offset: (j['offset'] as num).toDouble(),
        elevation: (j['elevation'] as num).toDouble(),
      );
}

class SurfaceData {
  final String name;
  final String type;
  final List<SurfacePoint> points;

  const SurfaceData({
    required this.name,
    required this.type,
    required this.points,
  });

  factory SurfaceData.fromJson(Map<String, dynamic> j) => SurfaceData(
        name: j['name'] as String,
        type: j['type'] as String,
        points: (j['points'] as List)
            .map((e) => SurfacePoint.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class SectionDetail {
  final double station;
  final String stationLabel;
  final SurfaceData? og;
  final SurfaceData? ew;
  final SurfaceData? asbuilt;
  final double cutArea;
  final double fillArea;

  const SectionDetail({
    required this.station,
    required this.stationLabel,
    this.og,
    this.ew,
    this.asbuilt,
    required this.cutArea,
    required this.fillArea,
  });

  factory SectionDetail.fromJson(Map<String, dynamic> j) {
    final surfaces = j['surfaces'] as Map<String, dynamic>;
    SurfaceData? parseSurf(String key) {
      final v = surfaces[key];
      if (v == null) return null;
      return SurfaceData.fromJson(v as Map<String, dynamic>);
    }

    return SectionDetail(
      station: (j['station'] as num).toDouble(),
      stationLabel: j['station_label'] as String,
      og: parseSurf('og'),
      ew: parseSurf('ew'),
      asbuilt: parseSurf('asbuilt'),
      cutArea: (j['cut_area'] as num).toDouble(),
      fillArea: (j['fill_area'] as num).toDouble(),
    );
  }
}

// ─── Harita Verisi ───────────────────────────────────────────────────────────

class AlignmentMapData {
  final String name;
  final List<LatLng> coordinates;

  const AlignmentMapData({required this.name, required this.coordinates});

  factory AlignmentMapData.fromJson(Map<String, dynamic> j) => AlignmentMapData(
        name: j['name'] as String,
        coordinates: (j['coordinates'] as List)
            .map((c) => LatLng(
                  (c[0] as num).toDouble(),
                  (c[1] as num).toDouble(),
                ))
            .toList(),
      );
}

class SectionMarker {
  final double station;
  final String stationLabel;
  final LatLng position;

  const SectionMarker({
    required this.station,
    required this.stationLabel,
    required this.position,
  });

  factory SectionMarker.fromJson(Map<String, dynamic> j) => SectionMarker(
        station: (j['station'] as num).toDouble(),
        stationLabel: j['station_label'] as String,
        position: LatLng(
          (j['lat'] as num).toDouble(),
          (j['lng'] as num).toDouble(),
        ),
      );
}

class AlignmentsResponse {
  final List<AlignmentMapData> alignments;
  final List<SectionMarker> sectionMarkers;

  const AlignmentsResponse({
    required this.alignments,
    required this.sectionMarkers,
  });

  factory AlignmentsResponse.fromJson(Map<String, dynamic> j) =>
      AlignmentsResponse(
        alignments: (j['alignments'] as List)
            .map((e) => AlignmentMapData.fromJson(e as Map<String, dynamic>))
            .toList(),
        sectionMarkers: (j['section_markers'] as List)
            .map((e) => SectionMarker.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}
