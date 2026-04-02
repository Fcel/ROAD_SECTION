"""
Demo LandXML dosyası oluşturur.
1 km güzergah, 51 kesit (her 20m), OG + EW yüzeyleri.
"""
import math


def _interp(x, xs, ys):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1] if x >= xs[-1] else ys[0]


def create_sample_landxml() -> bytes:
    start_e = 500000.0
    start_n = 4500000.0
    azimuth = math.radians(42.0)

    # Profil
    sta_pvi = [0, 150, 350, 600, 800, 1000]
    elv_pvi = [100.0, 103.5, 107.2, 105.8, 102.4, 100.8]

    end_e = start_e + 1000.0 * math.sin(azimuth)
    end_n = start_n + 1000.0 * math.cos(azimuth)

    pvi_lines = "\n".join(
        f"          <PVI>{sta} {elv:.3f}</PVI>"
        for sta, elv in zip(sta_pvi, elv_pvi)
    )

    cs_blocks = []
    for i in range(51):
        sta = i * 20.0
        cl_elev = _interp(sta, sta_pvi, elv_pvi)

        # OG – doğal arazi (hafif engebeli)
        og_pts = []
        for off in range(-25, 26, 2):
            noise = math.sin(off * 0.4 + sta * 0.008) * 0.9
            side_slope = abs(off) * 0.015
            og_elev = cl_elev - 1.8 + side_slope + noise
            og_pts.append(f"{off:.1f} {og_elev:.3f}")
        og_list = " ".join(og_pts)

        # EW – terasman (trapez yol profili)
        road_hw = 6.5   # yarı genişlik
        cut_slope = 1.5  # yarma şevi (1.5:1)
        fill_slope = 1.75  # dolgu şevi
        ew_pts = []
        for off in [-25.0, -(road_hw + 4), -road_hw, -road_hw / 2,
                    0.0, road_hw / 2, road_hw, road_hw + 4, 25.0]:
            if abs(off) <= road_hw:
                ew_elev = cl_elev + 0.5 - abs(off) * 0.02  # çatı eğimi
            elif abs(off) <= road_hw + 4:
                extra = abs(off) - road_hw
                ew_elev = cl_elev + 0.5 - road_hw * 0.02 - extra * 0.5
            else:
                extra = abs(off) - (road_hw + 4)
                ew_elev = cl_elev + 0.5 - road_hw * 0.02 - 4 * 0.5 - extra * 0.3
            ew_pts.append(f"{off:.1f} {ew_elev:.3f}")
        ew_list = " ".join(ew_pts)

        cs_blocks.append(f"""    <CrossSect sta="{sta:.3f}">
      <CrossSectSurf name="NETCAD-OG(ARAZI)">
        <PntList2D>{og_list}</PntList2D>
      </CrossSectSurf>
      <CrossSectSurf name="NETCAD-EW(FORMASYON)">
        <PntList2D>{ew_list}</PntList2D>
      </CrossSectSurf>
    </CrossSect>""")

    cross_sects = "\n".join(cs_blocks)

    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<LandXML xmlns="http://www.landxml.org/schema/LandXML-1.2" version="1.2"
         date="2026-04-01" time="09:00:00">
  <CoordinateSystem epsgCode="32636" desc="WGS84 / UTM zone 36N"/>
  <Alignments>
    <Alignment name="SAMPLE_ROAD" length="1000.000" staStart="0.000">
      <CoordGeom>
        <Line length="1000.000">
          <Start>{start_n:.3f} {start_e:.3f}</Start>
          <End>{end_n:.3f} {end_e:.3f}</End>
        </Line>
      </CoordGeom>
      <Profile>
        <ProfAlign name="VERTICAL_1">
{pvi_lines}
        </ProfAlign>
      </Profile>
    </Alignment>
  </Alignments>
  <CrossSects>
{cross_sects}
  </CrossSects>
</LandXML>"""

    return xml.encode("utf-8")
