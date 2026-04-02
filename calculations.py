"""
Geometrik hesaplamalar: cut/fill alanları, interpolasyon, mesafe.
"""
import math
import numpy as np
from typing import List, Optional, Tuple
from landxml_parser import CrossSection, CrossSectionSurface, CrossSectionPoint, AlignmentData, ProfilePoint


def interpolate_profile(profile_points: List[ProfilePoint], station: float) -> Optional[float]:
    """Verilen stasyonda profil kotunu interpolate et."""
    if not profile_points:
        return None
    if station <= profile_points[0].station:
        return profile_points[0].elevation
    if station >= profile_points[-1].station:
        return profile_points[-1].elevation
    for i in range(len(profile_points) - 1):
        p1, p2 = profile_points[i], profile_points[i+1]
        if p1.station <= station <= p2.station:
            t = (station - p1.station) / (p2.station - p1.station)
            return p1.elevation + t * (p2.elevation - p1.elevation)
    return None


def station_to_coords(alignment: AlignmentData, station: float) -> Optional[Tuple[float, float]]:
    """Stasyona karşılık gelen (X, Y) koordinatını hesapla."""
    coords = alignment.coord_points
    stations = alignment.stations
    if len(coords) < 2 or len(stations) < 2:
        return None
    if station <= stations[0]:
        return coords[0]
    if station >= stations[-1]:
        return coords[-1]
    for i in range(len(stations) - 1):
        if stations[i] <= station <= stations[i+1]:
            t = (station - stations[i]) / (stations[i+1] - stations[i])
            x = coords[i][0] + t * (coords[i+1][0] - coords[i][0])
            y = coords[i][1] + t * (coords[i+1][1] - coords[i][1])
            return (x, y)
    return None


def coords_to_station_offset(alignment: AlignmentData, easting: float, northing: float) -> Tuple[float, float]:
    """
    Verilen (E, N) koordinatından en yakın stasyonu ve offseti hesapla.
    Returns: (station, offset) - offset > 0 sağ, < 0 sol
    """
    coords = alignment.coord_points
    stations = alignment.stations
    if len(coords) < 2:
        return 0.0, 0.0

    min_dist = float('inf')
    best_station = stations[0]
    best_offset = 0.0

    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i+1]
        dx = x2 - x1
        dy = y2 - y1
        seg_len = math.sqrt(dx*dx + dy*dy)
        if seg_len < 1e-10:
            continue
        # Noktanın segmente projeksiyonu
        t = ((easting - x1) * dx + (northing - y1) * dy) / (seg_len * seg_len)
        t = max(0.0, min(1.0, t))
        px = x1 + t * dx
        py = y1 + t * dy
        dist = math.sqrt((easting - px)**2 + (northing - py)**2)
        if dist < min_dist:
            min_dist = dist
            best_station = stations[i] + t * (stations[i+1] - stations[i])
            # Offset yönü: sağ taraf pozitif
            # Alignment yönü boyunca dik
            perp_x = -dy / seg_len
            perp_y = dx / seg_len
            cross = (easting - px) * perp_x + (northing - py) * perp_y
            best_offset = min_dist if cross >= 0 else -min_dist

    return best_station, best_offset


def _interp_elevation_at_offset(surface: CrossSectionSurface, offset: float) -> Optional[float]:
    """Yüzey üzerindeki verilen offsetteki kotu interpolate et."""
    pts = surface.points
    if not pts:
        return None
    pts_sorted = sorted(pts, key=lambda p: p.offset)
    if offset <= pts_sorted[0].offset:
        return pts_sorted[0].elevation
    if offset >= pts_sorted[-1].offset:
        return pts_sorted[-1].elevation
    for i in range(len(pts_sorted) - 1):
        p1, p2 = pts_sorted[i], pts_sorted[i+1]
        if p1.offset <= offset <= p2.offset:
            t = (offset - p1.offset) / (p2.offset - p1.offset)
            return p1.elevation + t * (p2.elevation - p1.elevation)
    return None


def compute_cut_fill(cross_section: CrossSection, og_surface: CrossSectionSurface,
                     ew_surface: CrossSectionSurface) -> Tuple[float, float]:
    """
    OG ve EW yüzeyleri arasındaki kesim ve dolgu alanlarını hesapla (m²).

    Cut (yarma): EW < OG (yeri kazıyoruz)
    Fill (dolgu): EW > OG (malzeme koyuyoruz)

    Returns: (cut_area, fill_area)
    """
    og_pts = sorted(og_surface.points, key=lambda p: p.offset)
    ew_pts = sorted(ew_surface.points, key=lambda p: p.offset)

    if not og_pts or not ew_pts:
        return 0.0, 0.0

    # Tüm unique offset değerlerini birleştir
    all_offsets = sorted(set(
        [p.offset for p in og_pts] + [p.offset for p in ew_pts]
    ))

    # Her offsette her iki yüzeyin kotunu interpolate et
    og_elevs = []
    ew_elevs = []
    valid_offsets = []

    for off in all_offsets:
        og_e = _interp_elevation_at_offset(og_surface, off)
        ew_e = _interp_elevation_at_offset(ew_surface, off)
        if og_e is not None and ew_e is not None:
            og_elevs.append(og_e)
            ew_elevs.append(ew_e)
            valid_offsets.append(off)

    if len(valid_offsets) < 2:
        return 0.0, 0.0

    # Trapez kuralıyla alan hesabı
    cut_area = 0.0
    fill_area = 0.0

    for i in range(len(valid_offsets) - 1):
        dx = valid_offsets[i+1] - valid_offsets[i]
        d1 = ew_elevs[i] - og_elevs[i]
        d2 = ew_elevs[i+1] - og_elevs[i+1]

        if d1 >= 0 and d2 >= 0:
            fill_area += dx * (d1 + d2) / 2
        elif d1 <= 0 and d2 <= 0:
            cut_area += dx * abs(d1 + d2) / 2
        else:
            # Kesişim noktası
            t = abs(d1) / (abs(d1) + abs(d2))
            x_cross = valid_offsets[i] + t * dx
            dx1 = x_cross - valid_offsets[i]
            dx2 = valid_offsets[i+1] - x_cross

            if d1 < 0:
                cut_area += dx1 * abs(d1) / 2
                fill_area += dx2 * abs(d2) / 2
            else:
                fill_area += dx1 * abs(d1) / 2
                cut_area += dx2 * abs(d2) / 2

    return cut_area, fill_area


def get_section_surfaces(cross_section: CrossSection) -> Tuple[
    Optional[CrossSectionSurface],
    Optional[CrossSectionSurface],
    Optional[CrossSectionSurface]
]:
    """OG, EW ve as-built yüzeylerini döndür."""
    og = ew = asbuilt = None
    for surf in cross_section.surfaces:
        if surf.surface_type == 'og' and og is None:
            og = surf
        elif surf.surface_type == 'ew' and ew is None:
            ew = surf
        elif surf.surface_type == 'asbuilt' and asbuilt is None:
            asbuilt = surf
    # Fallback: eğer sınıflandırılmamışsa ilk iki yüzeyi kullan
    if og is None and len(cross_section.surfaces) >= 1:
        og = cross_section.surfaces[0]
    if ew is None and len(cross_section.surfaces) >= 2:
        ew = cross_section.surfaces[1]
    return og, ew, asbuilt


def find_nearest_section(cross_sections, station: float) -> Optional[CrossSection]:
    """Verilen stasyona en yakın kesiti bul."""
    if not cross_sections:
        return None
    return min(cross_sections, key=lambda cs: abs(cs.station - station))


def format_station(station: float) -> str:
    """Stasyonu KM+M formatında formatla (örn: 907+600)."""
    km = int(station // 1000)
    m = station % 1000
    return f"{km:03d}+{m:03.0f}"
