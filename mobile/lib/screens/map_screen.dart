import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../app_state.dart';
import '../models.dart';

class MapScreen extends StatefulWidget {
  const MapScreen({super.key});

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  final MapController _mapController = MapController();
  bool _hasZoomed = false;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final alignData = state.alignmentsResponse;

    if (alignData == null || alignData.alignments.isEmpty) {
      return const Center(child: _NoMapData());
    }

    // Haritanın ilk açılışında alignment'a zoom yap
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_hasZoomed && alignData.alignments.isNotEmpty) {
        _zoomToAlignment(alignData.alignments.first.coordinates);
        _hasZoomed = true;
      }
    });

    return FlutterMap(
      mapController: _mapController,
      options: MapOptions(
        initialCenter: _center(alignData.alignments.first.coordinates),
        initialZoom: 14.0,
        backgroundColor: const Color(0xFF0D1117),
      ),
      children: [
        // OSM tile katmanı
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'com.roadsection.roadmobile',
          tileBuilder: _darkTileBuilder,
        ),

        // Güzergah çizgisi
        PolylineLayer(
          polylines: alignData.alignments
              .map(
                (a) => Polyline(
                  points: a.coordinates,
                  color: const Color(0xFF4A9EFF),
                  strokeWidth: 3.5,
                ),
              )
              .toList(),
        ),

        // Kesit işaretçileri
        CircleLayer(
          circles: alignData.sectionMarkers
              .map(
                (m) => CircleMarker(
                  point: m.position,
                  radius: 4,
                  color: _markerColor(m.station, state.selectedStation),
                  borderColor: Colors.white24,
                  borderStrokeWidth: 1,
                  useRadiusInMeter: false,
                ),
              )
              .toList(),
        ),

        // Tıklanabilir kesit işaretçileri (daha büyük hit alanı)
        MarkerLayer(
          markers: alignData.sectionMarkers
              .map(
                (m) => Marker(
                  point: m.position,
                  width: 20,
                  height: 20,
                  child: GestureDetector(
                    onTap: () => _onSectionTap(context, m),
                    child: const SizedBox.expand(),
                  ),
                ),
              )
              .toList(),
        ),

        // Seçili kesit etiketi
        _SelectedStationBadge(
          markers: alignData.sectionMarkers,
          selectedStation: state.selectedStation,
        ),
      ],
    );
  }

  void _zoomToAlignment(List<LatLng> coords) {
    if (coords.isEmpty) return;
    final bounds = LatLngBounds.fromPoints(coords);
    _mapController.fitCamera(
      CameraFit.bounds(
        bounds: bounds,
        padding: const EdgeInsets.all(40),
      ),
    );
  }

  LatLng _center(List<LatLng> coords) {
    if (coords.isEmpty) return const LatLng(41.0, 29.0);
    double lat = 0, lng = 0;
    for (final c in coords) {
      lat += c.latitude;
      lng += c.longitude;
    }
    return LatLng(lat / coords.length, lng / coords.length);
  }

  Color _markerColor(double station, double selectedStation) {
    return (station - selectedStation).abs() < 0.5
        ? const Color(0xFFF0C040) // seçili: sarı
        : const Color(0xFF8B949E); // normal: gri
  }

  void _onSectionTap(BuildContext context, SectionMarker marker) {
    context.read<AppState>().selectStation(marker.station);
    // Kesitler tabına geç
    context.read<AppState>().setTabIndex(1);
  }

  Widget _darkTileBuilder(
      BuildContext context, Widget tile, TileImage tileImage) {
    return ColorFiltered(
      colorFilter: const ColorFilter.matrix([
        -0.9, 0, 0, 0, 255,
        0, -0.9, 0, 0, 255,
        0, 0, -0.9, 0, 255,
        0, 0, 0, 1, 0,
      ]),
      child: tile,
    );
  }
}

class _SelectedStationBadge extends StatelessWidget {
  final List<SectionMarker> markers;
  final double selectedStation;

  const _SelectedStationBadge({
    required this.markers,
    required this.selectedStation,
  });

  @override
  Widget build(BuildContext context) {
    final sel = markers
        .where((m) => (m.station - selectedStation).abs() < 0.5)
        .toList();
    if (sel.isEmpty) return const SizedBox.shrink();

    return MarkerLayer(
      markers: [
        Marker(
          point: sel.first.position,
          width: 80,
          height: 30,
          alignment: Alignment.topCenter,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
            decoration: BoxDecoration(
              color: const Color(0xFFF0C040),
              borderRadius: BorderRadius.circular(4),
            ),
            child: Text(
              sel.first.stationLabel,
              style: const TextStyle(
                color: Colors.black,
                fontSize: 11,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _NoMapData extends StatelessWidget {
  const _NoMapData();

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.map_outlined, size: 48, color: Color(0xFF8B949E)),
        const SizedBox(height: 12),
        Text(
          'Harita verisi bulunamadı',
          style: Theme.of(context)
              .textTheme
              .bodySmall
              ?.copyWith(fontSize: 14),
        ),
        const SizedBox(height: 4),
        const Text(
          'LandXML dosyasında koordinat bilgisi yok',
          style: TextStyle(color: Color(0xFF8B949E), fontSize: 12),
        ),
      ],
    );
  }
}
