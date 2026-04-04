"""
RoadSection Mobile API - FastAPI Backend
LandXML verilerini mobil uygulama için REST API olarak sunar.
"""
import sys
import os
import uuid
import math
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from landxml_parser import parse_landxml
from calculations import (
    compute_cut_fill,
    get_section_surfaces,
    format_station,
    station_to_coords,
)
from sample_data import create_sample_landxml

# PyProj koordinat dönüşümü için
try:
    from pyproj import Transformer
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False

app = FastAPI(
    title="RoadSection Mobile API",
    version="1.0.0",
    description="Yol kesiti analizi için mobil API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Bellek içi session deposu
sessions: dict = {}


# ─── Yardımcı fonksiyonlar ───────────────────────────────────────────────────

def _coords_to_wgs84(coords: list, epsg: Optional[int]) -> list:
    """Koordinatları WGS84'e (lat/lng) dönüştür.

    LandXML formatında koordinatlar (Northing, Easting) sırasında saklanır.
    always_xy=True ile pyproj transform(Easting, Northing) bekler.
    """
    if not PYPROJ_AVAILABLE or epsg is None:
        if coords and abs(coords[0][0]) <= 180 and abs(coords[0][1]) <= 90:
            return [[c[1], c[0]] for c in coords]
        return [[0.0, 0.0] for _ in coords]
    try:
        transformer = Transformer.from_crs(
            f"EPSG:{epsg}", "EPSG:4326", always_xy=True
        )
        result = []
        for coord in coords:
            # LandXML koordinatları (N, E) sırasında parse edilir
            northing, easting = coord[0], coord[1]
            lon, lat = transformer.transform(easting, northing)
            result.append([lat, lon])
        return result
    except Exception:
        return [[0.0, 0.0] for _ in coords]


def _build_project_summary(parse_result, session_id: str) -> dict:
    alignments_info = []
    for align in parse_result.alignments:
        section_count = len(parse_result.cross_sections)
        alignments_info.append({
            "name": align.name,
            "length": round(align.length, 2),
            "sta_start": round(align.sta_start, 3),
            "sta_end": round(align.sta_end, 3),
            "total_sections": section_count,
            "epsg": align.epsg,
        })
    return {
        "session_id": session_id,
        "filename": parse_result.filename,
        "alignments": alignments_info,
        "total_sections": parse_result.total_stations,
        "surfaces_found": parse_result.surfaces_found,
        "sta_start": round(parse_result.sta_start, 3),
        "sta_end": round(parse_result.sta_end, 3),
        "alignment_length": round(parse_result.alignment_length, 2),
    }


def _compute_all_sections(parse_result) -> list:
    """Tüm kesitler için cut/fill hesapla, hacim dahil."""
    sections = []
    for cs in parse_result.cross_sections:
        og, ew, _ = get_section_surfaces(cs)
        cut_area, fill_area = 0.0, 0.0
        if og and ew:
            cut_area, fill_area = compute_cut_fill(cs, og, ew)
        sections.append({
            "station": cs.station,
            "station_label": format_station(cs.station),
            "cut_area": round(cut_area, 3),
            "fill_area": round(fill_area, 3),
            "cut_volume": 0.0,
            "fill_volume": 0.0,
        })

    # Hacim: Ortalama alan yöntemi (prismatoid)
    for i in range(1, len(sections)):
        dist = sections[i]["station"] - sections[i - 1]["station"]
        if dist > 0:
            avg_cut = (sections[i]["cut_area"] + sections[i - 1]["cut_area"]) / 2
            avg_fill = (sections[i]["fill_area"] + sections[i - 1]["fill_area"]) / 2
            sections[i]["cut_volume"] = round(avg_cut * dist, 2)
            sections[i]["fill_volume"] = round(avg_fill * dist, 2)
    return sections


# ─── Endpoints ───────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "ok", "service": "RoadSection Mobile API v1.0"}


@app.get("/health")
async def health():
    return {"status": "healthy", "sessions": len(sessions)}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """LandXML dosyası yükle ve parse et."""
    if not file.filename.lower().endswith((".xml", ".landxml")):
        raise HTTPException(400, "Sadece .xml veya .landxml dosyaları kabul edilir.")
    content = await file.read()
    try:
        parse_result = parse_landxml(content, file.filename)
    except Exception as e:
        raise HTTPException(422, f"LandXML parse hatası: {e}")

    session_id = str(uuid.uuid4())
    sessions[session_id] = parse_result
    return _build_project_summary(parse_result, session_id)


@app.get("/api/sample")
async def load_sample():
    """Örnek LandXML verisi yükle."""
    content = create_sample_landxml()
    parse_result = parse_landxml(content, "ornek_yol.xml")
    session_id = str(uuid.uuid4())
    sessions[session_id] = parse_result
    return _build_project_summary(parse_result, session_id)


@app.get("/api/project/{session_id}")
async def get_project(session_id: str):
    """Proje özeti."""
    if session_id not in sessions:
        raise HTTPException(404, "Oturum bulunamadı.")
    return _build_project_summary(sessions[session_id], session_id)


@app.get("/api/alignments/{session_id}")
async def get_alignments(session_id: str):
    """Harita için güzergah koordinatları (WGS84) ve kesit noktaları."""
    if session_id not in sessions:
        raise HTTPException(404, "Oturum bulunamadı.")
    parse_result = sessions[session_id]

    alignments = []
    for align in parse_result.alignments:
        wgs84_coords = _coords_to_wgs84(align.coord_points, align.epsg)
        alignments.append({
            "name": align.name,
            "coordinates": wgs84_coords,
            "stations": align.stations,
        })

    # Kesit koordinatları
    section_markers = []
    if parse_result.alignments:
        align = parse_result.alignments[0]
        for cs in parse_result.cross_sections:
            coord = station_to_coords(align, cs.station)
            if coord:
                wgs = _coords_to_wgs84([coord], align.epsg)
                if wgs and wgs[0] != [0.0, 0.0]:
                    section_markers.append({
                        "station": cs.station,
                        "station_label": format_station(cs.station),
                        "lat": wgs[0][0],
                        "lng": wgs[0][1],
                    })

    return {"alignments": alignments, "section_markers": section_markers}


@app.get("/api/sections/{session_id}")
async def get_sections(session_id: str):
    """Tüm kesitlerin özet listesi (cut/fill alanları ve hacimleri)."""
    if session_id not in sessions:
        raise HTTPException(404, "Oturum bulunamadı.")
    sections = _compute_all_sections(sessions[session_id])
    total_cut_vol = sum(s["cut_volume"] for s in sections)
    total_fill_vol = sum(s["fill_volume"] for s in sections)
    return {
        "sections": sections,
        "total_cut_volume": round(total_cut_vol, 2),
        "total_fill_volume": round(total_fill_vol, 2),
    }


@app.get("/api/section/{session_id}/{station}")
async def get_section_detail(session_id: str, station: float):
    """Belirli bir stasyonun kesit detayları (grafik için)."""
    if session_id not in sessions:
        raise HTTPException(404, "Oturum bulunamadı.")
    parse_result = sessions[session_id]

    if not parse_result.cross_sections:
        raise HTTPException(404, "Kesit bulunamadı.")

    closest = min(
        parse_result.cross_sections, key=lambda s: abs(s.station - station)
    )
    og, ew, asbuilt = get_section_surfaces(closest)
    cut_area, fill_area = 0.0, 0.0
    if og and ew:
        cut_area, fill_area = compute_cut_fill(closest, og, ew)

    def surf_to_dict(surf):
        if surf is None:
            return None
        return {
            "name": surf.name,
            "type": surf.surface_type,
            "points": [
                {"offset": p.offset, "elevation": p.elevation}
                for p in surf.points
            ],
        }

    return {
        "station": closest.station,
        "station_label": format_station(closest.station),
        "surfaces": {
            "og": surf_to_dict(og),
            "ew": surf_to_dict(ew),
            "asbuilt": surf_to_dict(asbuilt),
        },
        "cut_area": round(cut_area, 3),
        "fill_area": round(fill_area, 3),
    }


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Oturumu sil."""
    sessions.pop(session_id, None)
    return {"status": "deleted"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
