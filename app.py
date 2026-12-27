from __future__ import annotations

import os
import urllib.request
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import streamlit as st
import streamlit.components.v1 as components

from src.queries import (
    FilterCuaca,
    daftar_kategori,
    daftar_lokasi,
    data_detail,
    distribusi_per_provinsi,
    heatmap_jam_bulan,
    kejadian_ekstrem,
    kpi_ringkasan,
    ringkasan_harian,
    ringkasan_per_kota,
    tambah_moving_average,
    tren_temporal,
)
from src.utils import (
    TANGGAL_MAX,
    TANGGAL_MIN,
    VARIABEL,
    WILAYAH,
    cek_file_data,
    format_delta,
    format_nilai,
    format_persen,
    info_variabel,
)

# ---------------------------------------------------------------------------
# Konfigurasi halaman & tema visual "Langit Kaca"
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="CuacaNusa: Cuaca Per Jam 38 Ibu Kota Provinsi (2021–2025)",
    page_icon="🌧️",
    layout="wide",
)

WARNA = {
    "samudra": "#DCEEFF",
    "palung": "rgba(255,255,255,0.72)",
    "garis": "rgba(10,60,130,0.12)",
    "kabut": "#48668A",
    "embun": "#0A2342",
    "langit": "#1F6FE5",
    "gerimis": "#14B4E3",
}
PALET_BIRU = ["#1F6FE5", "#14B4E3", "#0B3D91", "#6FA8F7", "#0E8FB0", "#8FC2FF", "#3550D4", "#5FD3F0"]
SKALA_BIRU = [[0.0, "#EAF5FF"], [0.4, "#85C8F7"], [0.75, "#1F6FE5"], [1.0, "#0A2A66"]]
DATARAN_B64 = (Path(__file__).parent / "assets" / "daratan_1_5deg.b64").read_text().strip()

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="st-"], .stMarkdown, .stMetric, button, input, textarea {{
        font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
    }}
    body {{
        background: linear-gradient(125deg, #BFE0FF 0%, #E9F5FF 30%, #9FCBFF 60%, #D7ECFF 100%) fixed;
        background-size: 260% 260%;
        animation: cn-langit 28s ease-in-out infinite;
    }}
    @keyframes cn-langit {{ 0%, 100% {{ background-position: 0% 40%; }} 50% {{ background-position: 100% 60%; }} }}
    [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"],
    [data-testid="stHeader"], [data-testid="stBottomBlockContainer"] {{ background: transparent !important; }}
    [data-testid="stAppViewContainer"] {{ position: relative; z-index: 1; }}

    .st-key-cn_hero, div[data-testid="stMetric"], [data-testid="stSidebar"],
    .stTabs [data-baseweb="tab-panel"], [data-testid="stTabPanel"], .cn-insight {{
        background: rgba(255,255,255,0.46);
        -webkit-backdrop-filter: blur(16px) saturate(150%);
        backdrop-filter: blur(16px) saturate(150%);
        border: 1px solid rgba(255,255,255,0.7);
        box-shadow: 0 18px 40px -24px rgba(11,61,145,0.45), inset 0 1px 0 rgba(255,255,255,0.8);
    }}
    [data-testid="stSidebar"] {{ border-width: 0 1px 0 0; box-shadow: none; }}

    .cn-insight {{
        border-radius: 16px;
        padding: 0.85rem 1.1rem;
        margin: 0.55rem 0 1.1rem 0;
        color: {WARNA['embun']};
        font-size: 0.94rem;
        line-height: 1.55;
        border-left: 4px solid {WARNA['langit']};
    }}
    .cn-insight strong {{ color: #0A2A66; }}

    .st-key-cn_hero {{ border-radius: 26px; padding: 1.6rem 1.8rem 0.6rem 1.8rem; margin-bottom: 1.2rem; overflow: hidden; }}
    .cn-judul {{ font-size: clamp(2.6rem, 4.4vw, 4rem); font-weight: 800; letter-spacing: -0.04em; line-height: 1;
        margin: 1.4rem 0 0.8rem 0; padding: 0; white-space: nowrap;
        background: linear-gradient(100deg, #0A2A66 0%, #1F6FE5 45%, #14B4E3 70%, #0A2A66 100%);
        background-size: 220% 100%; -webkit-background-clip: text; background-clip: text; color: transparent;
        animation: cn-kilap 9s ease-in-out infinite; }}
    @keyframes cn-kilap {{ 0%, 100% {{ background-position: 0% 0; }} 50% {{ background-position: 100% 0; }} }}
    .cn-sub {{ color: {WARNA['kabut']}; font-size: 1.05rem; line-height: 1.55; max-width: 34ch; margin: 0; }}
    .cn-status {{ display: inline-block; margin-top: 1.1rem; padding: 0.35rem 0.9rem; border-radius: 999px;
        background: rgba(31,111,229,0.10); border: 1px solid rgba(31,111,229,0.25);
        color: {WARNA['langit']}; font-weight: 700; font-size: 0.9rem; }}
    .cn-petunjuk {{ color: {WARNA['kabut']}; font-size: 0.8rem; margin-top: 0.9rem; opacity: 0.8; }}

    div[data-testid="stMetric"] {{ border-radius: 18px; padding: 1.05rem 1.2rem; transition: transform .25s ease, box-shadow .25s ease; }}
    div[data-testid="stMetric"]:hover {{ transform: translateY(-4px); box-shadow: 0 24px 40px -22px rgba(11,61,145,0.6), inset 0 1px 0 #fff; }}
    div[data-testid="stMetricLabel"] p {{ color: {WARNA['kabut']}; font-weight: 600; }}
    div[data-testid="stMetricValue"] {{ color: {WARNA['embun']}; font-weight: 800; letter-spacing: -0.02em;
        font-variant-numeric: tabular-nums; font-size: clamp(1.35rem, 2.1vw, 1.95rem); }}
    div[data-testid="stMetricDelta"] {{ background: transparent !important; padding-left: 0; }}
    div[data-testid="stMetricDelta"] div {{ color: {WARNA['langit']}; }}
    div[data-testid="stMetricDelta"] svg {{ display: none; }}

    button[data-testid="stSidebarCollapseButton"] span,
    button[data-testid="stBaseButton-headerNoPadding"] span {{
        font-size: 0 !important;
        line-height: 0 !important;
    }}
    button[data-testid="stSidebarCollapseButton"]::after,
    button[data-testid="stBaseButton-headerNoPadding"]::after {{
        content: "☰";
        font-size: 1.15rem;
        line-height: 1;
        color: {WARNA['embun']};
    }}

    .stTabs [data-baseweb="tab-list"] {{ gap: 0.5rem; border: none; }}
    .stTabs [data-baseweb="tab"], [data-testid="stTab"] {{ padding: 0.55rem 1.1rem !important; border-radius: 999px !important; color: {WARNA['kabut']}; font-weight: 700;
        background: rgba(255,255,255,0.35); border: 1px solid rgba(255,255,255,0.6); transition: all .2s ease; }}
    .stTabs [aria-selected="true"] {{ color: #FFFFFF; background: linear-gradient(100deg, {WARNA['langit']}, {WARNA['gerimis']});
        border-color: transparent; box-shadow: 0 10px 22px -12px rgba(31,111,229,0.8); }}
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
    .stTabs [data-baseweb="tab-panel"], [data-testid="stTabPanel"] {{ border-radius: 22px; padding: 1.2rem 1.4rem; margin-top: 0.8rem;
        animation: cn-muncul 0.4s ease-out; }}
    @keyframes cn-muncul {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
    h2, h3 {{ color: {WARNA['embun']}; letter-spacing: -0.01em; font-weight: 750; }}
    .stDownloadButton button {{ background: linear-gradient(100deg, {WARNA['langit']}, {WARNA['gerimis']}); color: #fff;
        border: none; font-weight: 700; border-radius: 999px; }}
    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; transition: none !important; }} }}
    </style>
    """,
    unsafe_allow_html=True,
)

components.html(
    """
    <script>
    (function () {
      const P = window.parent, D = P.document;
      if (P.__cuacanusa) return;
      P.__cuacanusa = true;
      const hemat = P.matchMedia('(prefers-reduced-motion: reduce)').matches;

      const kanvas = D.createElement('canvas');
      kanvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:0';
      D.body.prepend(kanvas);
      const g = kanvas.getContext('2d');
      let L = 0, T = 0, tetes = [], kilat = 0, petir = null, kilatBerikut = 6000;
      function ukur() {
        const r = P.devicePixelRatio || 1;
        L = P.innerWidth; T = P.innerHeight; kanvas.width = L * r; kanvas.height = T * r; g.setTransform(r, 0, 0, r, 0, 0);
        tetes = Array.from({length: Math.round(L * T / 7000)}, () => baru(true));
      }
      function baru(acak) {
        const z = Math.random();
        return {x: Math.random() * (L + 200) - 100, y: acak ? Math.random() * T : -20,
                v: 6 + z * 10, p: 8 + z * 18, a: 0.10 + z * 0.22, w: 0.6 + z * 0.9};
      }
      function buatPetir() {
        let x = L * (0.25 + Math.random() * 0.6), y = 0, titik = [[x, y]];
        while (y < T * (0.35 + Math.random() * 0.25)) { x += (Math.random() - 0.5) * 60; y += 18 + Math.random() * 26; titik.push([x, y]); }
        return titik;
      }
      let lalu = P.performance.now();
      function gambar(kini) {
        const dt = Math.min(50, kini - lalu); lalu = kini;
        g.clearRect(0, 0, L, T);
        g.lineCap = 'round';
        for (const d of tetes) {
          d.y += d.v * dt / 16; d.x += d.v * 0.22 * dt / 16;
          if (d.y > T + 30) Object.assign(d, baru(false));
          g.strokeStyle = 'rgba(25,75,160,' + d.a + ')'; g.lineWidth = d.w;
          g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x - d.p * 0.22, d.y - d.p); g.stroke();
        }
        kilatBerikut -= dt;
        if (kilatBerikut <= 0) { kilat = 1; petir = buatPetir(); kilatBerikut = 9000 + Math.random() * 9000; }
        if (kilat > 0) {
          const k = kilat > 0.7 ? 1 : (kilat > 0.55 ? 0.25 : kilat);
          g.fillStyle = 'rgba(255,255,255,' + (0.45 * k) + ')'; g.fillRect(0, 0, L, T);
          if (petir) {
            g.strokeStyle = 'rgba(255,255,255,' + k + ')'; g.lineWidth = 2.2; g.shadowColor = '#9fdcff'; g.shadowBlur = 18;
            g.beginPath(); petir.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.shadowBlur = 0;
          }
          kilat -= dt / 650;
        }
        P.requestAnimationFrame(gambar);
      }
      if (!hemat) { ukur(); P.addEventListener('resize', ukur); P.requestAnimationFrame(gambar); }

      const pola = /^(-?[\\d.]+(?:,\\d+)?)(.*)$/;
      const angkaDari = teks => { const m = (teks || '').match(pola); return m ? parseFloat(m[1].replace(/\\./g, '').replace(',', '.')) : 0; };
      function daun(el) { while (el.firstElementChild) el = el.firstElementChild; return el; }
      function jalankan(el, teks) {
        const node = el.firstChild, m = teks.match(pola);
        if (!node || node.nodeType !== 3 || !m || hemat) { el.__cnTulis = teks; return; }
        const ke = angkaDari(teks), dari = el.__cnTulis === undefined ? 0 : angkaDari(el.__cnTulis);
        const des = (m[1].split(',')[1] || '').length, akhir = m[2];
        const tanda = el.__cnTanda = {}, mulai = P.performance.now(), lama = 1100;
        (function langkah(t) {
          if (el.__cnTanda !== tanda) return;
          const u = Math.min(1, Math.max(0, (t - mulai) / lama)), e = 1 - Math.pow(1 - u, 3);
          const tulis = u < 1
            ? (dari + (ke - dari) * e).toLocaleString('id-ID', {minimumFractionDigits: des, maximumFractionDigits: des}) + akhir
            : teks;
          el.__cnTulis = tulis; node.nodeValue = tulis;
          if (u < 1) P.requestAnimationFrame(langkah);
        })(mulai);
      }
      function periksa() {
        D.querySelectorAll('[data-testid="stMetricValue"]').forEach(kotak => {
          const el = daun(kotak), teks = el.textContent.trim();
          if (teks && teks !== el.__cnTulis) jalankan(el, teks);
        });
      }
      let dijadwal = false;
      new P.MutationObserver(() => {
        if (dijadwal) return; dijadwal = true;
        P.requestAnimationFrame(() => { dijadwal = false; periksa(); });
      }).observe(D.body, {childList: true, subtree: true, characterData: true});
      periksa();
    })();
    </script>
    """,
    height=0,
)
slot_hero = st.empty()


def html_globe(df_lokasi: pl.DataFrame, kota_aktif: set[str]) -> str:
    import json

    kota = [
        {"n": b["kota"], "p": b["provinsi"], "la": float(b["lat"]), "lo": float(b["lon"]),
         "a": (not kota_aktif) or (b["kota"] in kota_aktif)}
        for b in df_lokasi.iter_rows(named=True)
    ]
    return (
        """
<div id="w" style="position:relative;width:100%;height:370px;-webkit-mask-image:linear-gradient(transparent,#000 14%,#000 86%,transparent);mask-image:linear-gradient(transparent,#000 14%,#000 86%,transparent)"><canvas id="c" style="width:100%;height:100%;cursor:grab"></canvas>
<div id="t" style="position:absolute;pointer-events:none;padding:4px 10px;border-radius:999px;font:600 12px 'Plus Jakarta Sans',system-ui;
 background:rgba(255,255,255,.85);color:#0A2342;box-shadow:0 6px 16px -8px rgba(11,61,145,.5);opacity:0;transition:opacity .15s"></div></div>
<style>html,body{margin:0;background:transparent;overflow:hidden}</style>
<script>
const KOTA = __KOTA__, B64 = "__DARAT__", LANGKAH = 1.5;
const hemat = matchMedia('(prefers-reduced-motion: reduce)').matches;
const bit = Uint8Array.from(atob(B64), c => c.charCodeAt(0)), darat = [];
const nLat = 180 / LANGKAH, nLon = 360 / LANGKAH;
for (let i = 0; i < nLat; i++) for (let j = 0; j < nLon; j++) {
  const k = i * nLon + j; if (bit[k >> 3] & (128 >> (k & 7))) darat.push([-90 + LANGKAH * (i + .5), -180 + LANGKAH * (j + .5)]);
}
const c = document.getElementById('c'), g = c.getContext('2d'), tip = document.getElementById('t');
let W, H, R, cx, cy;
function ukur() { const r = devicePixelRatio || 1; W = c.clientWidth; H = c.clientHeight;
  c.width = W * r; c.height = H * r; g.setTransform(r, 0, 0, r, 0, 0); R = Math.min(W * 0.42, H * 0.6); cx = W * 0.52; cy = H * 0.54; }
ukur(); addEventListener('resize', ukur);
const rad = Math.PI / 180, miring = -8 * rad;
let putar = 118, tarik = null, lajuTarik = 0, kursor = null, t0 = performance.now();
function proyeksi(la, lo) {
  const a = la * rad, b = (lo - putar) * rad;
  let x = Math.cos(a) * Math.sin(b), y = Math.sin(a), z = Math.cos(a) * Math.cos(b);
  const y2 = y * Math.cos(miring) - z * Math.sin(miring), z2 = y * Math.sin(miring) + z * Math.cos(miring);
  return [cx + R * x, cy - R * y2, z2];
}
const jakarta = KOTA.find(k => k.n === 'Jakarta');
function busur(a, b, u) {
  const v = p => [Math.cos(p.la*rad)*Math.cos(p.lo*rad), Math.cos(p.la*rad)*Math.sin(p.lo*rad), Math.sin(p.la*rad)];
  const A = v(a), Bv = v(b), d = Math.acos(Math.min(1, A[0]*Bv[0]+A[1]*Bv[1]+A[2]*Bv[2])) || 1e-6;
  const s1 = Math.sin((1-u)*d)/Math.sin(d), s2 = Math.sin(u*d)/Math.sin(d);
  const p = [s1*A[0]+s2*Bv[0], s1*A[1]+s2*Bv[1], s1*A[2]+s2*Bv[2]], h = 1 + 0.12 * Math.sin(Math.PI*u);
  const la = Math.asin(p[2]) / rad, lo = Math.atan2(p[1], p[0]) / rad, q = proyeksi(la, lo);
  return [cx + (q[0]-cx)*h, cy + (q[1]-cy)*h, q[2]];
}
function gambar(kini) {
  const t = (kini - t0) / 1000;
  if (!tarik) { lajuTarik *= 0.9; putar += lajuTarik; if (Math.abs(lajuTarik) < 0.02 && !hemat) putar += (118 + 38*Math.sin(t*0.22) - putar) * 0.02; }
  g.clearRect(0, 0, W, H);
  const atm = g.createRadialGradient(cx, cy, R*0.9, cx, cy, R*1.16);
  atm.addColorStop(0, 'rgba(20,180,227,0.35)'); atm.addColorStop(1, 'rgba(20,180,227,0)');
  g.fillStyle = atm; g.beginPath(); g.arc(cx, cy, R*1.16, 0, 7); g.fill();
  const laut = g.createRadialGradient(cx - R*.35, cy - R*.4, R*.1, cx, cy, R);
  laut.addColorStop(0, 'rgba(255,255,255,0.95)'); laut.addColorStop(1, 'rgba(143,194,255,0.55)');
  g.fillStyle = laut; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.fill();
  g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 1.2; g.stroke();
  for (const [la, lo] of darat) { const [x, y, z] = proyeksi(la, lo); if (z <= 0) continue;
    g.fillStyle = 'rgba(31,111,229,' + (0.18 + 0.55*z) + ')'; g.fillRect(x - 1.1, y - 1.1, 2.2, 2.2); }
  if (jakarta) KOTA.forEach((k, i) => { if (!k.a || k === jakarta) return;
    const u = ((t * 0.35 + i * 0.137) % 1); g.beginPath();
    for (let s = 0; s <= 24; s++) { const [x, y, z] = busur(jakarta, k, s/24); if (z < 0) { g.moveTo(x, y); continue; } s ? g.lineTo(x, y) : g.moveTo(x, y); }
    g.strokeStyle = 'rgba(20,180,227,0.28)'; g.lineWidth = 1; g.stroke();
    const [x, y, z] = busur(jakarta, k, u); if (z > 0) { g.fillStyle = 'rgba(255,255,255,0.95)'; g.beginPath(); g.arc(x, y, 1.8, 0, 7); g.fill(); } });
  let dekat = null, jarak = 14;
  KOTA.forEach((k, i) => { const [x, y, z] = proyeksi(k.la, k.lo); if (z <= 0) return;
    const denyut = (t * 0.6 + i * 0.071) % 1, aktif = k.a;
    if (aktif && !hemat) { g.strokeStyle = 'rgba(20,180,227,' + (1 - denyut) * 0.8 + ')'; g.lineWidth = 1.2;
      g.beginPath(); g.arc(x, y, 3 + denyut * 11, 0, 7); g.stroke(); }
    g.shadowColor = '#14B4E3'; g.shadowBlur = aktif ? 10 : 0;
    g.fillStyle = aktif ? '#ffffff' : 'rgba(72,102,138,0.45)'; g.beginPath(); g.arc(x, y, aktif ? 3.2 : 2.4, 0, 7); g.fill();
    g.shadowBlur = 0;
    if (kursor) { const d = Math.hypot(kursor[0] - x, kursor[1] - y); if (d < jarak) { jarak = d; dekat = [k, x, y]; } } });
  if (dekat) { tip.textContent = dekat[0].n + ', ' + dekat[0].p; tip.style.left = (dekat[1] + 12) + 'px'; tip.style.top = (dekat[2] - 30) + 'px'; tip.style.opacity = 1; }
  else tip.style.opacity = 0;
  requestAnimationFrame(gambar);
}
c.addEventListener('pointerdown', e => { tarik = e.clientX; c.setPointerCapture(e.pointerId); c.style.cursor = 'grabbing'; });
c.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(); kursor = [e.clientX - r.left, e.clientY - r.top];
  if (tarik !== null) { lajuTarik = -(e.clientX - tarik) * 0.25; putar += lajuTarik; tarik = e.clientX; } });
c.addEventListener('pointerup', () => { tarik = null; c.style.cursor = 'grab'; });
c.addEventListener('pointerleave', () => { kursor = null; });
requestAnimationFrame(gambar);
</script>
"""
        .replace("__KOTA__", json.dumps(kota))
        .replace("__DARAT__", DATARAN_B64)
    )


def tampilkan_hero(df_lokasi: pl.DataFrame, kota_aktif: set[str], jumlah_aktif: int) -> None:
    status = (
        f"Menampilkan {jumlah_aktif} dari 38 kota sesuai filter"
        if kota_aktif and jumlah_aktif < 38
        else "Menampilkan seluruh 38 kota"
    )
    with slot_hero.container(key="cn_hero"):
        kiri, kanan = st.columns([1, 1.25], vertical_alignment="center")
        with kiri:
            st.markdown(
                f"""<h1 class="cn-judul">CuacaNusa</h1>
                <p class="cn-sub">Cuaca per jam di 38 ibu kota provinsi Indonesia,
                dari 1 Januari 2021 sampai 31 Desember 2025.</p>
                <span class="cn-status">{status}</span>
                <p class="cn-petunjuk">Geser globe untuk memutar, arahkan kursor ke titik untuk melihat nama kota.</p>""",
                unsafe_allow_html=True,
            )
        with kanan:
            components.html(html_globe(df_lokasi, kota_aktif), height=375)


@st.cache_data(show_spinner=False)
def buat_csv_ringkasan(
    wilayah: tuple[str, ...],
    kota: tuple[str, ...],
    tanggal_mulai: object,
    tanggal_akhir: object,
    kategori: tuple[str, ...],
) -> bytes:
    """Menghasilkan byte CSV ringkasan harian dengan caching di level app.py."""
    flt = FilterCuaca(
        wilayah=list(wilayah),
        kota=list(kota),
        tanggal_mulai=tanggal_mulai,
        tanggal_akhir=tanggal_akhir,
        kategori=list(kategori),
    )
    df_r = ringkasan_harian(flt)
    return df_r.write_csv().encode("utf-8")


# Unduh otomatis dataset dari HuggingFace Datasets jika belum ada di lokal/cloud
PARQUET_URL = (
    "https://huggingface.co/datasets/nurul2604/cuaca-indonesia/"
    "resolve/main/cuaca_indonesia.parquet"
)
LOCAL_PARQUET_PATH = Path(os.environ.get("CUACA_PARQUET", "data/cuaca_indonesia.parquet"))

if not LOCAL_PARQUET_PATH.exists() and not os.environ.get("CUACA_PARQUET"):
    try:
        with st.spinner("Mengunduh dataset cuaca_indonesia.parquet dari HuggingFace Datasets..."):
            LOCAL_PARQUET_PATH.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(PARQUET_URL, LOCAL_PARQUET_PATH)
    except Exception as exc:
        st.error(f"Gagal mengunduh dataset secara otomatis: {exc}")

if not cek_file_data():
    st.error(
        "File dataset `data/cuaca_indonesia.parquet` belum ditemukan. "
        "Pastikan file sudah diunduh sesuai petunjuk di `data/README.md`."
    )
    st.stop()


def gaya_chart(fig: go.Figure, judul: str = "", tinggi: int = 440) -> go.Figure:
    fig.update_layout(
        title={"text": judul, "font": {"size": 15, "color": WARNA["embun"]}, "x": 0, "xanchor": "left"},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": WARNA["kabut"], "family": "Plus Jakarta Sans, system-ui, sans-serif"},
        colorway=PALET_BIRU,
        height=tinggi,
        margin={"l": 50, "r": 20, "t": 55, "b": 45},
        legend={"bgcolor": "rgba(0,0,0,0)", "font": {"color": WARNA["embun"]}},
        hoverlabel={"bgcolor": WARNA["palung"], "bordercolor": WARNA["langit"], "font": {"color": WARNA["embun"]}},
    )
    fig.update_xaxes(showgrid=False, linecolor=WARNA["garis"], zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=WARNA["garis"], zeroline=False)
    return fig


def tampilkan_insight(teks_html: str) -> None:
    st.markdown(f'<div class="cn-insight">{teks_html}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar: Filter Interaktif
# ---------------------------------------------------------------------------
df_lokasi = daftar_lokasi()
opsi_kategori = daftar_kategori()

with st.sidebar:
    st.header("Filter")

    pilihan_wilayah = st.multiselect(
        "Wilayah",
        options=WILAYAH,
        default=[],
        key="filter_wilayah",
        help="Kosongkan untuk menampilkan seluruh Indonesia.",
    )

    if pilihan_wilayah:
        df_kota_tersedia = df_lokasi.filter(pl.col("wilayah").is_in(pilihan_wilayah))
    else:
        df_kota_tersedia = df_lokasi
    opsi_kota = df_kota_tersedia["kota"].to_list()

    pilihan_kota = st.multiselect(
        "Provinsi / Kota",
        options=opsi_kota,
        default=[],
        key="filter_kota",
        help="Setiap provinsi diwakili oleh ibu kotanya.",
    )

    rentang_tanggal = st.slider(
        "Rentang Tanggal",
        min_value=TANGGAL_MIN,
        max_value=TANGGAL_MAX,
        value=(TANGGAL_MIN, TANGGAL_MAX),
        format="DD/MM/YYYY",
        key="filter_tanggal",
    )

    variabel_utama = st.selectbox(
        "Variabel Cuaca Utama",
        options=list(VARIABEL.keys()),
        index=0,
        format_func=lambda k: f"{VARIABEL[k]['label']} ({VARIABEL[k]['satuan']})",
        key="filter_variabel",
    )

    pilihan_kategori = st.multiselect(
        "Kategori Cuaca",
        options=opsi_kategori,
        default=[],
        key="filter_kategori",
    )

f = FilterCuaca(
    wilayah=pilihan_wilayah,
    kota=pilihan_kota,
    tanggal_mulai=rentang_tanggal[0],
    tanggal_akhir=rentang_tanggal[1],
    kategori=pilihan_kategori,
)

kota_aktif = set(df_kota_tersedia["kota"].to_list()) if not pilihan_kota else set(pilihan_kota)
tampilkan_hero(df_lokasi, kota_aktif if (pilihan_wilayah or pilihan_kota) else set(), len(kota_aktif))

info_var = info_variabel(variabel_utama)
label_var = f"{info_var['label']} ({info_var['satuan']})"
satuan_var = info_var["satuan"]

# ---------------------------------------------------------------------------
# Header: 4 Kartu Metrik KPI
# ---------------------------------------------------------------------------
kpi = kpi_ringkasan(f)
jumlah_jam = kpi.get("jumlah_jam") or 0

col1, col2, col3, col4 = st.columns(4)

if jumlah_jam == 0:
    col1.metric("Suhu rata-rata", "-")
    col2.metric("Total curah hujan", "-")
    col3.metric("Suhu tertinggi", "-")
    col4.metric("Jam hujan", "-")
    st.warning(
        "Tidak ada data yang sesuai dengan kombinasi filter saat ini. "
        "Coba ubah rentang tanggal, wilayah, atau kategori cuaca di sidebar."
    )
    st.stop()

with col1:
    st.metric(
        label="Suhu rata-rata",
        value=format_nilai(kpi["suhu_rata"], "°C", desimal=1),
        delta=format_delta(kpi["suhu_rata_delta"], "°C vs thn lalu", desimal=1),
    )

with col2:
    st.metric(
        label="Total curah hujan",
        value=format_nilai(kpi["hujan_total_mm"], "mm", desimal=1),
        delta=f"Rata-rata {format_nilai(kpi['hujan_per_kota_mm'], 'mm/kota', desimal=1)}",
        delta_color="off",
    )

with col3:
    waktu_maks = str(kpi["suhu_maks_waktu"])[:16] if kpi["suhu_maks_waktu"] else "-"
    st.metric(
        label="Suhu tertinggi",
        value=format_nilai(kpi["suhu_maks"], "°C", desimal=1),
        delta=f"{kpi['suhu_maks_kota']} • {waktu_maks}",
        delta_color="off",
    )

with col4:
    st.metric(
        label="Jam hujan",
        value=format_persen(kpi["persen_jam_hujan"], desimal=1),
        delta=f"Dari {kpi['jumlah_jam']:,}".replace(",", ".") + " jam observasi",
        delta_color="off",
    )

st.write("")

# ---------------------------------------------------------------------------
# Panel Visualisasi Utama (4 Tab, Total 6 Grafik Plotly & 5 Narasi Insight)
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "Tren waktu",
    "Distribusi & anomali",
    "Peta wilayah",
    "Data detail",
])

# === TAB 1: TREN TEMPORAL ===
with tab1:
    st.subheader(f"Tren Temporal — {label_var}")

    c_int, c_ma, c_kota = st.columns([1, 1, 1])
    with c_int:
        interval = st.selectbox(
            "Interval Agregasi",
            options=["hari", "minggu", "bulan", "tahun", "jam"],
            index=0,
            key="t1_interval",
            help="Gunakan 'jam' hanya jika rentang tanggal cukup pendek.",
        )
    with c_ma:
        jendela_default = 24 if interval == "jam" else 7
        jendela_ma = st.number_input(
            "Jendela Moving Average",
            min_value=2,
            max_value=60,
            value=jendela_default,
            step=1,
            key="t1_ma",
        )
    with c_kota:
        bisa_per_kota = 1 <= len(pilihan_kota) <= 8
        mode_per_kota = st.checkbox(
            "Pisahkan garis per kota",
            value=bisa_per_kota,
            disabled=len(pilihan_kota) == 0,
            key="t1_per_kota",
            help="Pilih minimal 1 kota di sidebar untuk membandingkan antar kota.",
        )

    df_tren = tren_temporal(
        f,
        variabel=variabel_utama,
        interval=interval,
        per_kota=mode_per_kota,
    )

    if df_tren.is_empty():
        st.info("Data tren kosong untuk filter saat ini.")
    else:
        df_tren_ma = tambah_moving_average(df_tren, jendela=int(jendela_ma))
        pdf_tren = df_tren_ma.to_pandas()
        kolom_ma = f"ma_{int(jendela_ma)}"
        palet_kota = PALET_BIRU

        if mode_per_kota and "kota" in pdf_tren.columns:
            fig_tren = px.line(
                pdf_tren,
                x="periode",
                y="nilai",
                color="kota",
                color_discrete_sequence=palet_kota,
                labels={"periode": "Waktu", "nilai": label_var, "kota": "Kota"},
            )
            gaya_chart(
                fig_tren,
                f"Perbandingan {label_var} per Kota (Interval: {interval})",
                tinggi=470,
            )
        else:
            fig_tren = go.Figure()
            fig_tren.add_trace(
                go.Scatter(
                    x=pdf_tren["periode"],
                    y=pdf_tren["nilai"],
                    mode="lines",
                    name=f"Nilai ({interval})",
                    line={"color": "#2F7FC1", "width": 1.2},
                    opacity=0.7,
                )
            )
            fig_tren.add_trace(
                go.Scatter(
                    x=pdf_tren["periode"],
                    y=pdf_tren[kolom_ma],
                    mode="lines",
                    name=f"Moving Average ({int(jendela_ma)})",
                    line={"color": WARNA["gerimis"], "width": 2.6},
                )
            )
            gaya_chart(
                fig_tren,
                f"Tren {label_var} & Moving Average ({int(jendela_ma)} {interval})",
                tinggi=470,
            )
            fig_tren.update_layout(xaxis_title="Waktu", yaxis_title=label_var)

        fig_tren.update_layout(xaxis_rangeslider_visible=True, hovermode="x unified")
        st.plotly_chart(fig_tren, use_container_width=True)

        # --- Narasi Insight 1: Tren Temporal ---
        nilai_valid = pdf_tren["nilai"].dropna()
        if not nilai_valid.empty:
            idx_maks = nilai_valid.idxmax()
            puncak_val = float(pdf_tren.loc[idx_maks, "nilai"])
            puncak_per = str(pdf_tren.loc[idx_maks, "periode"])[:10]
            rata_tren = float(nilai_valid.mean())
            tampilkan_insight(
                f"<strong>Insight Tren ({info_var['label']}):</strong> Pada agregasi per <em>{interval}</em>, "
                f"rata-rata berada di angka <strong>{format_nilai(rata_tren, satuan_var, desimal=2)}</strong> "
                f"dengan puncak tertinggi tercatat pada <strong>{puncak_per}</strong> sebesar "
                f"<strong>{format_nilai(puncak_val, satuan_var, desimal=2)}</strong>; garis <em>moving average</em> "
                f"({int(jendela_ma)} {interval}) membantu meredam fluktuasi jangka pendek."
            )

# === TAB 2: DISTRIBUSI & ANOMALI ===
with tab2:
    st.subheader(f"Distribusi per Provinsi — {label_var}")
    df_dist = distribusi_per_provinsi(f, variabel=variabel_utama)

    if df_dist.is_empty():
        st.info("Data distribusi tidak tersedia untuk filter saat ini.")
    else:
        pdf_dist = df_dist.to_pandas()
        fig_box = go.Figure()

        for _, row in pdf_dist.iterrows():
            warna_item = WARNA["langit"]
            fig_box.add_trace(
                go.Box(
                    x=[row["provinsi"]],
                    q1=[row["q1"]],
                    median=[row["median"]],
                    q3=[row["q3"]],
                    lowerfence=[row["minimum"]],
                    upperfence=[row["maksimum"]],
                    mean=[row["rata_rata"]],
                    name=str(row["provinsi"]),
                    marker={"color": warna_item},
                    line={"color": warna_item, "width": 2},
                    fillcolor=warna_item,
                    opacity=0.75,
                    showlegend=False,
                )
            )

        gaya_chart(
            fig_box,
            f"Sebaran Statistik (Min, Q1, Median, Q3, Max) {label_var} per Provinsi",
            tinggi=470,
        )
        fig_box.update_layout(
            xaxis_title="Provinsi",
            yaxis_title=label_var,
            xaxis_tickangle=-40,
        )
        st.plotly_chart(fig_box, use_container_width=True)

        # --- Narasi Insight 2: Distribusi per Provinsi ---
        if not pdf_dist.empty and "median" in pdf_dist.columns:
            baris_tertinggi = pdf_dist.loc[pdf_dist["median"].idxmax()]
            baris_terendah = pdf_dist.loc[pdf_dist["median"].idxmin()]
            tampilkan_insight(
                f"<strong>Insight Sebaran Provinsi:</strong> Median <em>{info_var['label'].lower()}</em> tertinggi "
                f"tercatat di <strong>{baris_tertinggi['provinsi']}</strong> "
                f"(<strong>{format_nilai(float(baris_tertinggi['median']), satuan_var, desimal=2)}</strong>), "
                f"sedangkan median terendah berada di <strong>{baris_terendah['provinsi']}</strong> "
                f"(<strong>{format_nilai(float(baris_terendah['median']), satuan_var, desimal=2)}</strong>)."
            )

    # --- Grafik Tambahan 5: Bar Chart Peringkat 10 Kota Terpanas ---
    st.subheader("Peringkat 10 Ibu Kota dengan Suhu Rata-Rata Tertinggi")
    df_suhu_kota = ringkasan_per_kota(f, variabel="suhu")
    if df_suhu_kota.is_empty():
        st.info("Data peringkat suhu kota tidak tersedia untuk filter saat ini.")
    else:
        pdf_panas = (
            df_suhu_kota.sort("nilai", descending=True)
            .head(10)
            .sort("nilai", descending=False)
            .to_pandas()
        )
        pdf_panas["nilai"] = pdf_panas["nilai"].astype(float)

        fig_panas = px.bar(
            pdf_panas,
            x="nilai",
            y="kota",
            orientation="h",
            color="nilai",
            color_continuous_scale=SKALA_BIRU,
            labels={"nilai": "Suhu Rata-Rata (°C)", "kota": "Ibu Kota Provinsi"},
        )
        gaya_chart(
            fig_panas,
            "Top 10 Ibu Kota Provinsi Berdasarkan Suhu Rata-Rata (°C)",
            tinggi=400,
        )
        fig_panas.update_layout(xaxis_title="Suhu Rata-Rata (°C)", yaxis_title="Kota")
        st.plotly_chart(fig_panas, use_container_width=True)

        top_row = pdf_panas.iloc[-1]
        tampilkan_insight(
            f"<strong>Insight Kota Terpanas:</strong> Di antara kota yang terfilter, "
            f"<strong>{top_row['kota']}</strong> menempati peringkat suhu rata-rata tertinggi "
            f"sebesar <strong>{format_nilai(float(top_row['nilai']), '°C', desimal=2)}</strong>."
        )

      # --- Grafik Tambahan 6: Bar Chart Persentase Kategori Cuaca ---
    st.subheader("Komposisi Persentase Kategori Cuaca")
    df_kat_sampel = data_detail(f, batas=50_000)
    kolom_kat = next(
        (c for c in ("kategori_cuaca", "kategori", "kondisi_cuaca", "cuaca") if c in df_kat_sampel.columns),
        None,
    )
    if df_kat_sampel.is_empty() or kolom_kat is None:
        st.info(
            f"Data kategori cuaca tidak ditemukan. Kolom tersedia: {df_kat_sampel.columns}"
        )
    else:
        df_kat = (
            df_kat_sampel.group_by(kolom_kat)
            .len()
            .sort("len", descending=True)
            .rename({kolom_kat: "kategori"})
        )
        total_kat = int(df_kat["len"].sum() or 1)
        pdf_kat = df_kat.with_columns(
            (pl.col("len") / total_kat * 100.0).alias("persen")
        ).to_pandas()

        fig_kat = px.bar(
            pdf_kat,
            x="kategori",
            y="persen",
            color="kategori",
            color_discrete_sequence=PALET_BIRU,
            labels={"kategori": "Kategori Cuaca", "persen": "Persentase Observasi (%)"},
        )
        gaya_chart(
            fig_kat,
            "Persentase Frekuensi Tiap Kategori Cuaca pada Data Terfilter",
            tinggi=390,
        )
        fig_kat.update_layout(
            xaxis_title="Kategori Cuaca",
            yaxis_title="Persentase (%)",
            showlegend=False,
        )
        st.plotly_chart(fig_kat, use_container_width=True)

        kat_utama = pdf_kat.iloc[0]
        tampilkan_insight(
            f"<strong>Insight Kategori Cuaca:</strong> Kategori dominan pada cuplikan data terfilter "
            f"adalah <strong>{kat_utama['kategori']}</strong> dengan porsi "
            f"<strong>{format_persen(float(kat_utama['persen']), desimal=1)}</strong> "
            f"(<strong>{int(kat_utama['len']):,}</strong>".replace(",", ".") + " jam tercatat)."
        )

    st.subheader(f"Pola Harian & Musiman (Heatmap Jam × Bulan) — {label_var}")
    df_hm = heatmap_jam_bulan(f, variabel=variabel_utama)
    if df_hm.is_empty():
        st.info("Data heatmap tidak tersedia.")
    else:
        kolom_bulan = [c for c in df_hm.columns if c != "jam"]
        nama_bulan = {
            "1": "Jan", "2": "Feb", "3": "Mar", "4": "Apr",
            "5": "Mei", "6": "Jun", "7": "Jul", "8": "Agu",
            "9": "Sep", "10": "Okt", "11": "Nov", "12": "Des",
        }
        label_x = [nama_bulan.get(b, b) for b in kolom_bulan]
        z_vals = df_hm.select(kolom_bulan).to_numpy()
        y_jam = df_hm["jam"].to_list()

        fig_hm = px.imshow(
            z_vals,
            x=label_x,
            y=y_jam,
            aspect="auto",
            color_continuous_scale=SKALA_BIRU,
            labels={"x": "Bulan", "y": "Jam Lokal (0–23)", "color": label_var},
        )
        gaya_chart(fig_hm, f"Rata-Rata {label_var} Berdasarkan Jam dan Bulan", tinggi=450)
        fig_hm.update_yaxes(dtick=2)
        st.plotly_chart(fig_hm, use_container_width=True)

    st.subheader(f"Deteksi Kejadian Ekstrem — {label_var}")
    c_pers, c_arah = st.columns([1, 1])
    with c_pers:
        persentil = st.slider(
            "Ambang Persentil",
            min_value=0.90,
            max_value=0.999,
            value=0.99,
            step=0.005,
            format="%.3f",
            key="t2_persentil",
        )
    with c_arah:
        arah = st.radio(
            "Arah Ekstrem",
            options=["atas", "bawah"],
            format_func=lambda a: "Ekstrem Tinggi (Atas)" if a == "atas" else "Ekstrem Rendah (Bawah)",
            horizontal=True,
            key="t2_arah",
        )

    df_ekstrem = kejadian_ekstrem(
        f,
        variabel=variabel_utama,
        persentil=float(persentil),
        arah=arah,
        batas=200,
    )
    if df_ekstrem.is_empty():
        st.info("Tidak ditemukan kejadian ekstrem pada ambang tersebut.")
    else:
        st.dataframe(df_ekstrem.to_pandas(), use_container_width=True, height=320)
        tampilkan_insight(
            f"<strong>Insight Kejadian Ekstrem:</strong> Pada ambang persentil <strong>{persentil:.3f}</strong> "
            f"(arah <em>{arah}</em>), teridentifikasi <strong>{df_ekstrem.height}</strong> baris "
            f"kejadian ekstrem teratas untuk variabel <em>{info_var['label'].lower()}</em>."
        )

# === TAB 3: PETA WILAYAH / SPASIAL ===
with tab3:
    st.subheader(f"Peta Sebaran Spasial 38 Ibu Kota Provinsi — {label_var}")
    df_kota = ringkasan_per_kota(f, variabel=variabel_utama)

    if df_kota.is_empty():
        st.info("Data spasial tidak tersedia untuk filter saat ini.")
    else:
        pdf_kota = df_kota.to_pandas().copy()
        pdf_kota["lat"] = pdf_kota["lat"].astype(float)
        pdf_kota["lon"] = pdf_kota["lon"].astype(float)
        pdf_kota["nilai"] = pdf_kota["nilai"].astype(float)
        pdf_kota["jam_hujan_lebat"] = pdf_kota["jam_hujan_lebat"].fillna(0).astype(int)
        pdf_kota["ukuran_titik"] = pdf_kota["jam_hujan_lebat"].clip(lower=1).astype(int)

        fig_map = px.scatter_map(
            pdf_kota,
            lat="lat",
            lon="lon",
            color="nilai",
            size="ukuran_titik",
            size_max=28,
            hover_name="kota",
            hover_data={
                "provinsi": True,
                "wilayah": True,
                "nilai": ":.2f",
                "jam_hujan_lebat": True,
                "lat": False,
                "lon": False,
                "ukuran_titik": False,
            },
            color_continuous_scale=SKALA_BIRU,
            map_style="carto-positron",
            zoom=3.8,
            center={"lat": -2.5, "lon": 118.0},
            labels={
                "nilai": label_var,
                "jam_hujan_lebat": "Jam Hujan Lebat",
            },
        )
        gaya_chart(
            fig_map,
            f"Warna: {label_var} | Ukuran Titik: Frekuensi Jam Hujan Lebat",
            tinggi=540,
        )
        fig_map.update_layout(margin={"r": 10, "t": 50, "l": 10, "b": 10})
        st.plotly_chart(fig_map, use_container_width=True)

        kota_puncak = pdf_kota.loc[pdf_kota["nilai"].idxmax()]
        total_lebat = int(pdf_kota["jam_hujan_lebat"].sum())
        tampilkan_insight(
            f"<strong>Insight Spasial:</strong> <strong>{kota_puncak['kota']}</strong> "
            f"({kota_puncak['provinsi']}) mencatat nilai <em>{info_var['label'].lower()}</em> tertinggi "
            f"sebesar <strong>{format_nilai(float(kota_puncak['nilai']), satuan_var, desimal=2)}</strong>, "
            f"dengan total <strong>{total_lebat:,}".replace(",", ".") + "</strong> jam hujan lebat "
            f"terakumulasi di seluruh titik yang tampil pada peta."
        )

# === TAB 4: TABEL DATA DETAIL & UNDUH CSV ===
with tab4:
    st.subheader("Cuplikan Data Detail (Maksimal 10.000 Baris)")
    df_det = data_detail(f, batas=10_000)
    st.dataframe(df_det.to_pandas(), use_container_width=True, height=430)

    st.subheader("Unduh Ringkasan Harian (CSV)")
    st.caption(
        "File CSV berisi ringkasan harian per kota (suhu rata-rata/min/maks, total hujan, "
        "kelembapan, angin, dan jumlah jam hujan lebat) sesuai filter yang aktif."
    )
    csv_bytes = buat_csv_ringkasan(
        tuple(pilihan_wilayah),
        tuple(pilihan_kota),
        rentang_tanggal[0],
        rentang_tanggal[1],
        tuple(pilihan_kategori),
    )
    st.download_button(
        label="Unduh ringkasan harian (CSV)",
        data=csv_bytes,
        file_name="cuacanusa_ringkasan_harian.csv",
        mime="text/csv",
    )
