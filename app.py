"""
RoadSection – Alignment & Earthworks Control
Streamlit web uygulaması
"""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from landxml_parser import parse_landxml, ParseResult, CrossSection
from calculations import (
    compute_cut_fill, get_section_surfaces,
    format_station, interpolate_profile,
    station_to_coords, find_nearest_section,
)
from sample_data import create_sample_landxml

# ─── Sayfa yapılandırması ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="RoadSection · Alignment & Earthworks",
    page_icon="🛣️",
    layout="wide",
)

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Genel */
html,body,[class*="css"]{font-family:'Inter','Segoe UI',sans-serif;}
.stApp{background:#0d1117;color:#e6edf3;}
section[data-testid="stSidebar"]{background:#0d1117 !important;}
section[data-testid="stSidebar"] > div{background:#161b22 !important;border-right:1px solid #30363d;}
#MainMenu,footer,header{visibility:hidden;}
.block-container{padding-top:1rem;}

/* Metrik kart */
.m-card{background:#161b22;border:1px solid #30363d;border-radius:10px;
        padding:14px 12px;text-align:center;margin:4px 0;}
.m-card .val{font-size:26px;font-weight:700;color:#4a9eff;}
.m-card .lbl{font-size:11px;color:#8b949e;text-transform:uppercase;
             letter-spacing:.06em;margin-top:3px;}

/* Badge */
.badge{display:inline-flex;align-items:center;gap:5px;
       padding:5px 12px;border-radius:20px;font-size:12px;font-weight:600;margin:3px;}
.b-ok{background:#0f2f1d;color:#56d364;border:1px solid #238636;}
.b-warn{background:#2d1b00;color:#f0883e;border:1px solid #d18616;}

/* Yüzey listesi */
.surf-item{display:flex;align-items:center;padding:7px 11px;
           background:#161b22;border-radius:7px;margin:3px 0;font-size:13px;}
.surf-dot{width:8px;height:8px;border-radius:50%;margin-right:9px;flex-shrink:0;}

/* Cut / Fill kutuları */
.cut-box{background:#2d0f0f;border:1px solid #f85149;border-radius:8px;
         padding:10px;text-align:center;}
.cut-box .lbl{color:#f85149;font-size:10px;text-transform:uppercase;letter-spacing:.05em;}
.cut-box .val{color:#ffa198;font-size:22px;font-weight:700;line-height:1.2;}
.fill-box{background:#0f2d18;border:1px solid #238636;border-radius:8px;
          padding:10px;text-align:center;}
.fill-box .lbl{color:#3fb950;font-size:10px;text-transform:uppercase;letter-spacing:.05em;}
.fill-box .val{color:#56d364;font-size:22px;font-weight:700;line-height:1.2;}

/* Info paneli */
.info-panel{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px;}
.sec-title{color:#8b949e;font-size:10px;text-transform:uppercase;
           letter-spacing:.08em;margin-bottom:10px;}

/* Tab özelleştirme */
.stTabs [data-baseweb="tab-list"]{background:#0d1117;border-bottom:1px solid #30363d;gap:0;}
.stTabs [data-baseweb="tab"]{color:#8b949e;background:transparent;
                              border-radius:0;padding:10px 18px;
                              border-bottom:2px solid transparent;}
.stTabs [aria-selected="true"]{color:#4a9eff !important;
                                border-bottom:2px solid #4a9eff !important;
                                background:transparent !important;}
.stTabs [data-baseweb="tab-panel"]{background:transparent;padding:14px 0;}

/* Butonlar */
.stButton>button{background:#1f6feb;color:#fff;border:none;border-radius:7px;
                 font-weight:600;}
.stButton>button:hover{background:#388bfd;color:#fff;}

/* Dataframe */
.stDataFrame{border:1px solid #30363d;border-radius:8px;}
</style>
""", unsafe_allow_html=True)

# ─── Oturum durumu ─────────────────────────────────────────────────────────────
if "data" not in st.session_state:
    st.session_state.data = None
if "idx" not in st.session_state:
    st.session_state.idx = 0

# ─── Yardımcı fonksiyonlar ─────────────────────────────────────────────────────

SURF_COLOR = {"og": "#8b949e", "ew": "#f0c040", "asbuilt": "#f0883e", "unknown": "#4a9eff"}
SURF_LABEL = {"og": "OG (Arazi)", "ew": "Design (EW)", "asbuilt": "As-built", "unknown": "Surface"}


def section_chart(cs: CrossSection, height: int = 380) -> go.Figure:
    fig = go.Figure()
    all_e = []

    for surf in cs.surfaces:
        if not surf.points:
            continue
        xs = [p.offset for p in surf.points]
        ys = [p.elevation for p in surf.points]
        all_e.extend(ys)
        color = SURF_COLOR.get(surf.surface_type, "#4a9eff")
        label = SURF_LABEL.get(surf.surface_type, surf.name)
        mode = "lines+markers" if surf.surface_type == "asbuilt" else "lines"
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode=mode, name=label,
            line=dict(color=color, width=2.5),
            marker=dict(color=color, size=6) if surf.surface_type == "asbuilt" else dict(size=0),
            hovertemplate="Offset: %{x:.2f}m<br>Kot: %{y:.3f}m<extra></extra>",
        ))

    if all_e:
        mn, mx = min(all_e), max(all_e)
        pad = max((mx - mn) * 0.18, 0.4)
        fig.add_shape(type="line", x0=0, x1=0,
                      y0=mn - pad, y1=mx + pad,
                      line=dict(color="#3fb950", width=1.5, dash="dot"))
        fig.add_annotation(x=0, y=mx + pad * 0.6, text="CL",
                           showarrow=False, font=dict(color="#3fb950", size=11))

    fig.update_layout(
        plot_bgcolor="#0d1117", paper_bgcolor="#0d1117",
        font=dict(color="#c9d1d9", size=12),
        xaxis=dict(title="Offset (m)", gridcolor="#21262d", zerolinecolor="#21262d", color="#8b949e"),
        yaxis=dict(title="Kot (m)", gridcolor="#21262d", zerolinecolor="#21262d", color="#8b949e"),
        legend=dict(bgcolor="#161b22", bordercolor="#30363d", borderwidth=1,
                    font=dict(color="#e6edf3", size=11),
                    orientation="h", x=1, xanchor="right", y=1.02, yanchor="bottom"),
        margin=dict(l=55, r=15, t=25, b=48),
        height=height,
        hovermode="x unified",
    )
    return fig


def alignment_chart(data: ParseResult) -> go.Figure | None:
    if not data.alignments or not data.alignments[0].coord_points:
        return None
    pts = data.alignments[0].coord_points
    if len(pts) < 2:
        return None
    es = [p[0] for p in pts]
    ns = [p[1] for p in pts]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=es, y=ns, mode="lines", name="Güzergah",
        line=dict(color="#f0c040", width=3),
        hovertemplate="E: %{x:.1f}<br>N: %{y:.1f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[es[0], es[-1]], y=[ns[0], ns[-1]],
        mode="markers+text",
        marker=dict(color=["#3fb950", "#f85149"], size=12),
        text=["BAŞ", "SON"], textposition="top center",
        textfont=dict(color="#e6edf3", size=11),
        showlegend=False, hoverinfo="skip",
    ))
    fig.update_layout(
        plot_bgcolor="#0d1117", paper_bgcolor="#0d1117",
        font=dict(color="#c9d1d9"),
        xaxis=dict(title="Easting (m)", gridcolor="#21262d", color="#8b949e",
                   scaleanchor="y", scaleratio=1),
        yaxis=dict(title="Northing (m)", gridcolor="#21262d", color="#8b949e"),
        legend=dict(bgcolor="#161b22", bordercolor="#30363d", borderwidth=1),
        margin=dict(l=55, r=15, t=20, b=48),
        height=420,
    )
    return fig


def profile_chart(data: ParseResult) -> go.Figure | None:
    if not data.alignments:
        return None
    pts = data.alignments[0].profile_points
    if not pts:
        return None
    stas = [p.station for p in pts]
    elevs = [p.elevation for p in pts]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=stas, y=elevs, mode="lines+markers", name="Profil",
        line=dict(color="#4a9eff", width=2.5),
        marker=dict(color="#388bfd", size=6),
        fill="tozeroy", fillcolor="rgba(31,111,235,0.18)",
        hovertemplate="Sta: %{x:.0f}m<br>Kot: %{y:.3f}m<extra></extra>",
    ))
    fig.update_layout(
        plot_bgcolor="#0d1117", paper_bgcolor="#0d1117",
        font=dict(color="#c9d1d9"),
        xaxis=dict(title="Stasyon (m)", gridcolor="#21262d", color="#8b949e"),
        yaxis=dict(title="Kot (m)", gridcolor="#21262d", color="#8b949e"),
        margin=dict(l=55, r=15, t=10, b=48),
        height=200, showlegend=False,
    )
    return fig


def cut_fill_at_cl(cs: CrossSection):
    og, ew, _ = get_section_surfaces(cs)
    if og and ew:
        return compute_cut_fill(cs, og, ew)
    return 0.0, 0.0


def badge(text, ok=True):
    cls = "b-ok" if ok else "b-warn"
    icon = "✓" if ok else "⚠"
    return f'<span class="badge {cls}">{icon} {text}</span>'


def surf_dot_color(name: str) -> str:
    n = name.upper()
    if any(k in n for k in ("OG", "ARAZI", "GROUND", "TERRAIN", "MEVCUT")):
        return SURF_COLOR["og"]
    if any(k in n for k in ("EW", "FORMASYON", "FORMATION", "DESIGN", "TERASMAN")):
        return SURF_COLOR["ew"]
    if any(k in n for k in ("BUILT",)):
        return SURF_COLOR["asbuilt"]
    return SURF_COLOR["unknown"]


# ─── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:18px 0 12px;">
      <div style="font-size:38px;margin-bottom:6px;">🛣️</div>
      <div style="font-size:20px;font-weight:700;color:#4a9eff;">RoadSection</div>
      <div style="font-size:11px;color:#6e7681;">Alignment &amp; Earthworks Control</div>
    </div>
    <hr style="border-color:#30363d;margin:0 0 14px;">
    """, unsafe_allow_html=True)

    st.markdown("**LandXML Dosyası Yükle**")
    uploaded = st.file_uploader(
        "XML seç", type=["xml", "landxml"],
        help="Civil 3D, Netcad veya OpenRoads'dan dışa aktarın",
        label_visibility="collapsed",
    )
    if uploaded:
        try:
            result = parse_landxml(uploaded.read(), uploaded.name)
            st.session_state.data = result
            st.session_state.idx = 0
        except Exception as exc:
            st.error(f"Hata: {exc}")

    if st.button("🔬 Örnek Veri Yükle", use_container_width=True):
        result = parse_landxml(create_sample_landxml(), "ornek.xml")
        st.session_state.data = result
        st.session_state.idx = 0

    d: ParseResult | None = st.session_state.data
    if d:
        has_profile = bool(d.alignments and d.alignments[0].profile_points)
        st.markdown(f"""
        <hr style="border-color:#30363d;margin:14px 0;">
        <div class="info-panel">
          <div class="sec-title">Yüklenen Dosya</div>
          <div style="font-size:12px;color:#4a9eff;word-break:break-all;margin-bottom:10px;">
            📄 {d.filename}
          </div>
          {badge("Güzergah yüklendi")}
          {badge("Profil yüklendi", has_profile)}
          {badge("Kesitler algılandı", d.total_stations > 0)}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"""
            <div class="m-card">
              <div class="val">{d.total_stations}</div>
              <div class="lbl">Kesit</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            km = d.alignment_length / 1000
            st.markdown(f"""
            <div class="m-card">
              <div class="val">{km:.2f}</div>
              <div class="lbl">km</div>
            </div>""", unsafe_allow_html=True)

# ─── Ana içerik ────────────────────────────────────────────────────────────────
data: ParseResult | None = st.session_state.data

if data is None:
    # Karşılama ekranı
    st.markdown("""
    <div style="text-align:center;padding:60px 20px 30px;">
      <div style="font-size:64px;margin-bottom:12px;">🛣️</div>
      <h1 style="color:#4a9eff;font-size:34px;margin-bottom:6px;">RoadSection</h1>
      <p style="color:#6e7681;font-size:16px;margin-bottom:40px;">
        Alignment &amp; Earthworks Control – Web
      </p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    cards = [
        ("📁", "1 · Proje Oluştur",
         "Sol panelden LandXML dosyası yükleyin veya örnek veriyi deneyin. "
         "Her proje güzergah, profil ve kesit verilerini içerebilir."),
        ("📊", "2 · Kesit Görüntüle",
         "Stasyon navigasyonuyla her kesitte Design (EW) ve Arazi (OG) "
         "profillerini karşılaştırın."),
        ("🏗️", "3 · Yarma / Dolgu",
         "Her stasyonda otomatik kesit alanı ve cut/fill derinliği hesaplayın, "
         "tabloya ve CSV'ye aktarın."),
    ]
    for col, (icon, title, desc) in zip([c1, c2, c3], cards):
        with col:
            st.markdown(f"""
            <div class="info-panel" style="min-height:160px;">
              <div style="font-size:26px;margin-bottom:10px;">{icon}</div>
              <div style="font-weight:700;color:#4a9eff;margin-bottom:8px;">{title}</div>
              <div style="color:#8b949e;font-size:13px;">{desc}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center;margin-top:32px;color:#6e7681;font-size:13px;">
      ← Sol panelden dosya yükleyin veya <b>Örnek Veri Yükle</b> butonuna tıklayın
    </div>""", unsafe_allow_html=True)

else:
    tab_track, tab_section, tab_reports, tab_project = st.tabs([
        "🗺️  Track", "📐  Kesit", "📋  Raporlar", "🗂️  Proje",
    ])

    # ── TRACK sekmesi ──────────────────────────────────────────────────────────
    with tab_track:
        col_map, col_cs = st.columns([3, 2], gap="medium")

        with col_map:
            st.markdown('<div style="color:#8b949e;font-size:11px;text-transform:uppercase;'
                        'letter-spacing:.07em;margin-bottom:10px;">GÜZERGAH HARİTASI</div>',
                        unsafe_allow_html=True)
            fig_map = alignment_chart(data)
            if fig_map:
                # Aktif kesit noktasını vurgula
                if data.cross_sections:
                    cs = data.cross_sections[st.session_state.idx]
                    pt = station_to_coords(data.alignments[0], cs.station) if data.alignments else None
                    if pt:
                        fig_map.add_trace(go.Scatter(
                            x=[pt[0]], y=[pt[1]], mode="markers",
                            marker=dict(color="#4a9eff", size=14, symbol="circle",
                                        line=dict(color="#fff", width=2)),
                            name="Aktif Kesit",
                            hovertemplate=f"Sta: {cs.station:.0f}m<extra></extra>",
                        ))
                st.plotly_chart(fig_map, use_container_width=True,
                                config={"displayModeBar": False})
            else:
                st.info("Bu dosyada koordinat verisi bulunamadı.")

        with col_cs:
            st.markdown('<div style="color:#8b949e;font-size:11px;text-transform:uppercase;'
                        'letter-spacing:.07em;margin-bottom:10px;">CANLI KESİT</div>',
                        unsafe_allow_html=True)
            if data.cross_sections:
                cs = data.cross_sections[st.session_state.idx]

                n1, n2, n3 = st.columns([1, 3, 1])
                with n1:
                    if st.button("◀", key="tp", use_container_width=True):
                        if st.session_state.idx > 0:
                            st.session_state.idx -= 1
                            st.rerun()
                with n2:
                    st.markdown(f"""
                    <div style="text-align:center;background:#161b22;border:1px solid #30363d;
                         border-radius:8px;padding:8px 4px;">
                      <div style="font-size:21px;font-weight:700;color:#e6edf3;">
                        {format_station(cs.station)}
                      </div>
                      <div style="font-size:10px;color:#8b949e;">STASYON</div>
                    </div>""", unsafe_allow_html=True)
                with n3:
                    if st.button("▶", key="tn", use_container_width=True):
                        if st.session_state.idx < len(data.cross_sections) - 1:
                            st.session_state.idx += 1
                            st.rerun()

                cut, fill = cut_fill_at_cl(cs)
                f1, f2 = st.columns(2)
                with f1:
                    st.markdown(f"""
                    <div class="cut-box" style="margin-top:8px;">
                      <div class="lbl">↓ YARMA</div>
                      <div class="val">{cut:.2f} m²</div>
                    </div>""", unsafe_allow_html=True)
                with f2:
                    st.markdown(f"""
                    <div class="fill-box" style="margin-top:8px;">
                      <div class="lbl">↑ DOLGU</div>
                      <div class="val">{fill:.2f} m²</div>
                    </div>""", unsafe_allow_html=True)

                st.plotly_chart(section_chart(cs, height=320),
                                use_container_width=True,
                                config={"displayModeBar": False})
            else:
                st.info("Bu dosyada kesit verisi bulunamadı.")

    # ── KESİT sekmesi ──────────────────────────────────────────────────────────
    with tab_section:
        if not data.cross_sections:
            st.info("Kesit verisi yok.")
        else:
            total = len(data.cross_sections)
            s1, s2, s3, s4 = st.columns([1, 1, 4, 1])
            with s1:
                if st.button("◀ Önceki", key="sp", use_container_width=True):
                    if st.session_state.idx > 0:
                        st.session_state.idx -= 1
                        st.rerun()
            with s2:
                if st.button("Sonraki ▶", key="sn", use_container_width=True):
                    if st.session_state.idx < total - 1:
                        st.session_state.idx += 1
                        st.rerun()
            with s4:
                st.markdown(
                    f'<div style="text-align:right;color:#8b949e;font-size:12px;'
                    f'padding-top:10px;">{st.session_state.idx+1} / {total}</div>',
                    unsafe_allow_html=True)

            new_idx = st.slider("Stasyon", 0, total - 1, st.session_state.idx,
                                label_visibility="collapsed", key="sslider")
            if new_idx != st.session_state.idx:
                st.session_state.idx = new_idx
                st.rerun()

            cs = data.cross_sections[st.session_state.idx]

            m1, m2 = st.columns([3, 1], gap="medium")
            with m1:
                st.markdown(f"""
                <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;
                     padding:10px 16px;margin-bottom:10px;">
                  <span style="font-size:22px;font-weight:700;color:#e6edf3;">
                    {format_station(cs.station)}
                  </span>
                  <span style="font-size:11px;color:#8b949e;margin-left:10px;">KESİT</span>
                </div>""", unsafe_allow_html=True)
                fig = section_chart(cs, height=460)
                st.plotly_chart(fig, use_container_width=True,
                                config={"displayModeBar": True})

            with m2:
                cut, fill = cut_fill_at_cl(cs)
                st.markdown("""
                <div style="color:#8b949e;font-size:10px;text-transform:uppercase;
                     letter-spacing:.07em;margin-bottom:8px;margin-top:42px;">
                  HAFRIYAT
                </div>""", unsafe_allow_html=True)
                st.markdown(f"""
                <div class="cut-box" style="margin-bottom:8px;">
                  <div class="lbl">↓ YARMA</div>
                  <div class="val">{cut:.2f}</div>
                  <div style="font-size:10px;color:#8b949e;">m²</div>
                </div>
                <div class="fill-box" style="margin-bottom:14px;">
                  <div class="lbl">↑ DOLGU</div>
                  <div class="val">{fill:.2f}</div>
                  <div style="font-size:10px;color:#8b949e;">m²</div>
                </div>""", unsafe_allow_html=True)

                st.markdown("""
                <div style="color:#8b949e;font-size:10px;text-transform:uppercase;
                     letter-spacing:.07em;margin-bottom:6px;">YÜZEYLER</div>""",
                            unsafe_allow_html=True)
                for surf in cs.surfaces:
                    color = SURF_COLOR.get(surf.surface_type, "#4a9eff")
                    st.markdown(f"""
                    <div class="surf-item">
                      <div class="surf-dot" style="background:{color};"></div>
                      <div style="font-size:12px;">{surf.name}</div>
                    </div>""", unsafe_allow_html=True)

    # ── RAPORLAR sekmesi ───────────────────────────────────────────────────────
    with tab_reports:
        has_profile = bool(data.alignments and data.alignments[0].profile_points)
        km = data.alignment_length / 1000

        r1, r2, r3, r4 = st.columns(4)
        for col, val, lbl in [
            (r1, data.total_stations, "Kesit Sayısı"),
            (r2, f"{km:.2f} km", "Güzergah Uzunluğu"),
            (r3, len(data.surfaces_found), "Yüzey Adedi"),
            (r4, len(data.alignments), "Güzergah"),
        ]:
            with col:
                st.markdown(f"""
                <div class="m-card">
                  <div class="val">{val}</div>
                  <div class="lbl">{lbl}</div>
                </div>""", unsafe_allow_html=True)

        if has_profile:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div style="font-weight:600;color:#e6edf3;margin-bottom:6px;">Düşey Profil</div>',
                        unsafe_allow_html=True)
            fig_prof = profile_chart(data)
            if fig_prof:
                st.plotly_chart(fig_prof, use_container_width=True,
                                config={"displayModeBar": False})

        if data.cross_sections:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div style="font-weight:600;color:#e6edf3;margin-bottom:6px;">Kesit Özeti</div>',
                        unsafe_allow_html=True)
            rows = []
            for cs in data.cross_sections:
                cut, fill = cut_fill_at_cl(cs)
                og, ew, ab = get_section_surfaces(cs)
                rows.append({
                    "Stasyon": format_station(cs.station),
                    "Km (m)": f"{cs.station:.1f}",
                    "Yüzey": len(cs.surfaces),
                    "OG": "✓" if og else "–",
                    "EW": "✓" if ew else "–",
                    "Yarma (m²)": f"{cut:.2f}" if cut > 0.01 else "–",
                    "Dolgu (m²)": f"{fill:.2f}" if fill > 0.01 else "–",
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True, height=400)
            csv = df.to_csv(index=False)
            st.download_button("⬇ CSV İndir", data=csv,
                               file_name=f"{data.filename.replace('.xml','')}_kesitler.csv",
                               mime="text/csv")

    # ── PROJE sekmesi ──────────────────────────────────────────────────────────
    with tab_project:
        has_profile = bool(data.alignments and data.alignments[0].profile_points)
        p1, p2 = st.columns(2, gap="medium")

        with p1:
            align = data.alignments[0] if data.alignments else None
            epsg_str = str(align.epsg) if (align and align.epsg) else "Bilinmiyor"
            km = data.alignment_length / 1000
            sta_range = (f"{format_station(data.sta_start)} → {format_station(data.sta_end)}"
                         if data.cross_sections else "–")
            rows_info = [
                ("Dosya adı", data.filename),
                ("Güzergah adı", align.name if align else "–"),
                ("Uzunluk", f"{km:.3f} km"),
                ("Koordinat sistemi (EPSG)", epsg_str),
                ("Kesit aralığı", sta_range),
                ("Toplam kesit", data.total_stations),
                ("Profil", "Var" if has_profile else "Yok"),
            ]
            table_html = "".join(
                f'<tr><td style="color:#8b949e;font-size:13px;padding:5px 0;">{k}</td>'
                f'<td style="color:#e6edf3;font-size:13px;text-align:right;">{v}</td></tr>'
                for k, v in rows_info
            )
            st.markdown(f"""
            <div class="info-panel">
              <div class="sec-title">Dosya Bilgileri</div>
              <table style="width:100%;border-collapse:collapse;">{table_html}</table>
            </div>""", unsafe_allow_html=True)

        with p2:
            surfaces = data.surfaces_found or []
            items_html = ""
            for name in surfaces[:30]:
                color = surf_dot_color(name)
                items_html += (
                    f'<div class="surf-item">'
                    f'<div class="surf-dot" style="background:{color};"></div>'
                    f'<div style="font-size:12px;">{name}</div>'
                    f'</div>'
                )
            if len(surfaces) > 30:
                items_html += (
                    f'<div style="color:#6e7681;font-size:12px;padding:6px 11px;">'
                    f'… ve {len(surfaces)-30} tane daha</div>'
                )
            st.markdown(f"""
            <div class="info-panel">
              <div class="sec-title">Bulunan Yüzeyler ({len(surfaces)})</div>
              {items_html if items_html else
               '<div style="color:#6e7681;font-size:13px;">Yüzey bulunamadı</div>'}
            </div>""", unsafe_allow_html=True)
