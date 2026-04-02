"""
LandXML Parser - Civil 3D, Netcad, OpenRoads formatlarını destekler.
"""
import re
import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict
import numpy as np

try:
    from lxml import etree as ET
    USING_LXML = True
except ImportError:
    import xml.etree.ElementTree as ET
    USING_LXML = False


@dataclass
class CrossSectionPoint:
    offset: float
    elevation: float


@dataclass
class CrossSectionSurface:
    name: str
    points: List[CrossSectionPoint]
    surface_type: str = "unknown"  # "og", "ew", "asbuilt"


@dataclass
class CrossSection:
    station: float
    name: str
    surfaces: List[CrossSectionSurface] = field(default_factory=list)


@dataclass
class ProfilePoint:
    station: float
    elevation: float


@dataclass
class AlignmentData:
    name: str
    sta_start: float
    sta_end: float
    length: float
    coord_points: List[Tuple[float, float]]  # (easting, northing)
    stations: List[float]                     # stations corresponding to coord_points
    profile_points: List[ProfilePoint] = field(default_factory=list)
    epsg: Optional[int] = None


@dataclass
class ParseResult:
    filename: str
    alignments: List[AlignmentData]
    cross_sections: List[CrossSection]
    surfaces_found: List[str]

    @property
    def total_stations(self) -> int:
        return len(self.cross_sections)

    @property
    def alignment_length(self) -> float:
        if self.alignments:
            return self.alignments[0].length
        return 0.0

    @property
    def sta_start(self) -> float:
        if self.cross_sections:
            return self.cross_sections[0].station
        return 0.0

    @property
    def sta_end(self) -> float:
        if self.cross_sections:
            return self.cross_sections[-1].station
        return 0.0


def _get_namespace(root) -> str:
    """Root element'ten namespace'i çıkar."""
    tag = root.tag
    match = re.match(r'\{(.+?)\}', tag)
    return match.group(1) if match else ''


def _ns(tag: str, namespace: str) -> str:
    if namespace:
        return f'{{{namespace}}}{tag}'
    return tag


def _find_all(element, path: str, namespace: str):
    """Namespace-aware findall."""
    parts = path.split('/')
    ns_path = '/'.join(_ns(p, namespace) for p in parts)
    return element.findall(ns_path)


def _find(element, path: str, namespace: str):
    parts = path.split('/')
    ns_path = '/'.join(_ns(p, namespace) for p in parts)
    return element.find(ns_path)


def _attr(element, name: str, default=None):
    if element is None:
        return default
    val = element.get(name)
    return val if val is not None else default


def _float(val, default=0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _classify_surface(name: str) -> str:
    """Yüzey tipini isimden belirle."""
    name_upper = name.upper()
    og_keywords = ['OG', 'ARAZI', 'GROUND', 'MEVCUT', 'EXISTING', 'TERRAIN', 'DTM', 'DEM']
    ew_keywords = ['EW', 'FORMASYON', 'DESIGN', 'TASARIM', 'TERASMAN', 'PLATFORM', 'SUBGRADE', 'FINISH']
    asbuilt_keywords = ['ASBUILT', 'AS-BUILT', 'AS_BUILT', 'BUILT', 'YAPILAN', 'MEVCUT_YOL']
    for kw in asbuilt_keywords:
        if kw in name_upper:
            return 'asbuilt'
    for kw in ew_keywords:
        if kw in name_upper:
            return 'ew'
    for kw in og_keywords:
        if kw in name_upper:
            return 'og'
    return 'unknown'


def _parse_pntlist2d(text: str) -> List[CrossSectionPoint]:
    """
    PntList2D parse eder. İki formatı destekler:
      - 'off,elev off,elev ...'  (virgüllü çiftler)
      - 'off elev off elev ...'  (ardışık boşlukla ayrılmış)
    """
    points = []
    if not text:
        return points
    tokens = re.split(r'\s+', text.strip())
    tokens = [t for t in tokens if t]
    if not tokens:
        return points

    # Virgüllü format mı?
    if any(',' in t for t in tokens):
        for pair in tokens:
            parts = pair.replace(',', ' ').split()
            if len(parts) >= 2:
                try:
                    points.append(CrossSectionPoint(float(parts[0]), float(parts[1])))
                except ValueError:
                    continue
    else:
        # Boşlukla ayrılmış: off elev off elev ...
        for i in range(0, len(tokens) - 1, 2):
            try:
                points.append(CrossSectionPoint(float(tokens[i]), float(tokens[i + 1])))
            except ValueError:
                continue
    return points


def _parse_pntlist3d(text: str) -> List[Tuple[float, float, float]]:
    """'x y z x y z ...' formatını parse et."""
    points = []
    if not text:
        return points
    vals = re.split(r'\s+', text.strip())
    for i in range(0, len(vals) - 2, 3):
        try:
            x = float(vals[i])
            y = float(vals[i+1])
            z = float(vals[i+2])
            points.append((x, y, z))
        except ValueError:
            continue
    return points


def _parse_cross_sections(root, namespace: str) -> Tuple[List[CrossSection], List[str]]:
    """CrossSects elementlerini parse et."""
    cross_sections = []
    all_surface_names = set()

    cross_sects_list = _find_all(root, 'CrossSects', namespace)
    # Nested CrossSects (Alignment içindeki)
    for align_elem in _find_all(root, 'Alignments/Alignment', namespace):
        nested = _find_all(align_elem, 'CrossSects', namespace)
        cross_sects_list.extend(nested)

    for cross_sects in cross_sects_list:
        for cs_elem in _find_all(cross_sects, 'CrossSect', namespace):
            sta = _float(_attr(cs_elem, 'sta', _attr(cs_elem, 'station', 0.0)))
            name = _attr(cs_elem, 'name', f'{sta:.3f}')
            cs = CrossSection(station=sta, name=name)

            for surf_elem in _find_all(cs_elem, 'CrossSectSurf', namespace):
                surf_name = _attr(surf_elem, 'name', 'Surface')
                all_surface_names.add(surf_name)
                surf_type = _classify_surface(surf_name)

                pntlist_elem = _find(surf_elem, 'PntList2D', namespace)
                if pntlist_elem is not None and pntlist_elem.text:
                    pts = _parse_pntlist2d(pntlist_elem.text)
                    if pts:
                        cs.surfaces.append(CrossSectionSurface(
                            name=surf_name,
                            points=pts,
                            surface_type=surf_type
                        ))

            # PntList2D doğrudan CrossSect içinde de olabilir
            pntlist_elem = _find(cs_elem, 'PntList2D', namespace)
            if pntlist_elem is not None and pntlist_elem.text and not cs.surfaces:
                pts = _parse_pntlist2d(pntlist_elem.text)
                if pts:
                    cs.surfaces.append(CrossSectionSurface(
                        name='Surface', points=pts, surface_type='og'
                    ))

            if cs.surfaces:
                cross_sections.append(cs)

    cross_sections.sort(key=lambda x: x.station)
    return cross_sections, sorted(list(all_surface_names))


def _parse_alignment_coords(align_elem, namespace: str) -> Tuple[List[Tuple[float, float]], List[float]]:
    """Alignment CoordGeom'dan koordinat ve station listesi oluştur."""
    coords = []
    stations = []
    sta_start = _float(_attr(align_elem, 'staStart', 0.0))
    current_sta = sta_start

    coord_geom = _find(align_elem, 'CoordGeom', namespace)
    if coord_geom is None:
        return coords, stations

    for child in coord_geom:
        tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag

        if tag == 'Line':
            start = _find(child, 'Start', namespace)
            end = _find(child, 'End', namespace)
            length = _float(_attr(child, 'length', 0.0))

            if start is not None and start.text:
                vals = start.text.strip().split()
                if len(vals) >= 2:
                    x, y = float(vals[0]), float(vals[1])
                    if not coords:
                        coords.append((x, y))
                        stations.append(current_sta)

            if end is not None and end.text:
                vals = end.text.strip().split()
                if len(vals) >= 2:
                    if coords:
                        last = coords[-1]
                        if length == 0.0:
                            length = math.sqrt((float(vals[0])-last[0])**2 + (float(vals[1])-last[1])**2)
                    current_sta += length
                    coords.append((float(vals[0]), float(vals[1])))
                    stations.append(current_sta)

        elif tag == 'Curve':
            start = _find(child, 'Start', namespace)
            end = _find(child, 'End', namespace)
            center = _find(child, 'Center', namespace)
            length = _float(_attr(child, 'length', 0.0))
            radius = _float(_attr(child, 'radius', 0.0))

            if start is not None and start.text and not coords:
                vals = start.text.strip().split()
                if len(vals) >= 2:
                    coords.append((float(vals[0]), float(vals[1])))
                    stations.append(current_sta)

            if end is not None and end.text:
                # Eğriyi yaklaşık olarak birkaç segmentle temsil et
                n_segs = max(4, int(length / 20))
                if coords and center is not None and center.text:
                    cv = center.text.strip().split()
                    cx, cy = float(cv[0]), float(cv[1])
                    px, py = coords[-1]
                    start_angle = math.atan2(py - cy, px - cx)
                    ev = end.text.strip().split()
                    ex, ey = float(ev[0]), float(ev[1])
                    end_angle = math.atan2(ey - cy, ex - cx)
                    r = radius if radius > 0 else math.sqrt((px-cx)**2+(py-cy)**2)
                    for i in range(1, n_segs + 1):
                        t = i / n_segs
                        angle = start_angle + t * (end_angle - start_angle)
                        xi = cx + r * math.cos(angle)
                        yi = cy + r * math.sin(angle)
                        seg_len = length / n_segs
                        current_sta += seg_len
                        coords.append((xi, yi))
                        stations.append(current_sta)
                else:
                    current_sta += length
                    vals = end.text.strip().split()
                    if len(vals) >= 2:
                        coords.append((float(vals[0]), float(vals[1])))
                        stations.append(current_sta)

        elif tag == 'Spiral':
            end = _find(child, 'End', namespace)
            length = _float(_attr(child, 'length', 0.0))
            current_sta += length
            if end is not None and end.text:
                vals = end.text.strip().split()
                if len(vals) >= 2:
                    coords.append((float(vals[0]), float(vals[1])))
                    stations.append(current_sta)

    return coords, stations


def _parse_profile(align_elem, namespace: str) -> List[ProfilePoint]:
    """Profile/ProfAlign'den profil noktalarını çıkar."""
    profile_points = []

    for profile in _find_all(align_elem, 'Profile', namespace):
        for prof_align in _find_all(profile, 'ProfAlign', namespace):
            for child in prof_align:
                tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                if tag == 'PVI':
                    if child.text:
                        vals = child.text.strip().split()
                        if len(vals) >= 2:
                            profile_points.append(ProfilePoint(
                                station=float(vals[0]),
                                elevation=float(vals[1])
                            ))
                    else:
                        sta = _attr(child, 'sta') or _attr(child, 'station')
                        elev = _attr(child, 'elev') or _attr(child, 'elevation')
                        if sta and elev:
                            profile_points.append(ProfilePoint(float(sta), float(elev)))

    profile_points.sort(key=lambda p: p.station)
    return profile_points


def _detect_epsg(root, namespace: str) -> Optional[int]:
    """Koordinat sistemini tespit et."""
    coord_sys = _find(root, 'CoordinateSystem', namespace)
    if coord_sys is None:
        return None
    epsg_code = _attr(coord_sys, 'epsgCode') or _attr(coord_sys, 'EPSGCode')
    if epsg_code:
        try:
            return int(epsg_code)
        except ValueError:
            pass
    # Horizontal datum / zone bilgisinden tahmin et
    horizontal = _attr(coord_sys, 'horizontalDatum', '')
    datum = _attr(coord_sys, 'datum', '')
    combined = (horizontal + datum).upper()
    # UTM zone tespiti
    zone_match = re.search(r'(\d{2})[NS]', combined)
    if zone_match:
        zone = int(zone_match.group(1))
        if 'S' in combined:
            return 32700 + zone
        return 32600 + zone
    return None


def parse_landxml(content: bytes, filename: str = "file.xml") -> ParseResult:
    """
    LandXML dosyasını parse et.

    Args:
        content: XML dosyasının byte içeriği
        filename: Dosya adı

    Returns:
        ParseResult nesnesi
    """
    try:
        root = ET.fromstring(content)
    except Exception as e:
        raise ValueError(f"XML parse hatası: {e}")

    namespace = _get_namespace(root)
    epsg = _detect_epsg(root, namespace)

    # Alignments parse
    alignments = []
    for align_elem in _find_all(root, 'Alignments/Alignment', namespace):
        name = _attr(align_elem, 'name', 'Alignment')
        sta_start = _float(_attr(align_elem, 'staStart', 0.0))
        length = _float(_attr(align_elem, 'length', 0.0))
        sta_end = sta_start + length

        coord_points, station_list = _parse_alignment_coords(align_elem, namespace)
        profile_points = _parse_profile(align_elem, namespace)

        # Uzunluğu hesapla
        if length == 0.0 and len(coord_points) >= 2:
            total = 0.0
            for i in range(1, len(coord_points)):
                dx = coord_points[i][0] - coord_points[i-1][0]
                dy = coord_points[i][1] - coord_points[i-1][1]
                total += math.sqrt(dx*dx + dy*dy)
            length = total
            sta_end = sta_start + length

        alignments.append(AlignmentData(
            name=name,
            sta_start=sta_start,
            sta_end=sta_end,
            length=length,
            coord_points=coord_points,
            stations=station_list,
            profile_points=profile_points,
            epsg=epsg
        ))

    # Cross sections parse
    cross_sections, surfaces_found = _parse_cross_sections(root, namespace)

    # Eğer alignment uzunluğu cross section'lardan daha iyi belirlenebiliyorsa güncelle
    if cross_sections and alignments and alignments[0].length == 0.0:
        alignments[0].sta_end = cross_sections[-1].station
        alignments[0].length = cross_sections[-1].station - cross_sections[0].station

    return ParseResult(
        filename=filename,
        alignments=alignments,
        cross_sections=cross_sections,
        surfaces_found=surfaces_found
    )
