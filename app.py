"""Dashboard Pemantauan Berita Politik & Bencana Indonesia.

Produk Data Interaktif — Tugas 2 Analisis Big Data.
Backend: DuckDB (SQL di atas Parquet) + Polars. Frontend: Streamlit + Plotly.
"""
from __future__ import annotations

from datetime import date, timedelta

import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analitik, pipeline
from src.utils import format_angka_ringkas

st.set_page_config(
    page_title="Dashboard Berita Politik & Bencana Indonesia",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALET = px.colors.qualitative.Set2


@st.cache_resource(show_spinner="Menyiapkan koneksi data...")
def muat_koneksi():
    """Buka satu koneksi DuckDB untuk seluruh sesi (dibuat sekali per proses)."""
    return pipeline.buat_koneksi()


@st.cache_data(ttl="1h", max_entries=100, show_spinner="Menghitung agregat...")
def hitung_dashboard(wilayah, isu, portal, tgl_awal, tgl_akhir, granularitas):
    """Agregasi DuckDB untuk satu kombinasi filter. Hasilnya selalu ringkasan."""
    con = muat_koneksi()
    return pipeline.ambil_ringkasan_dashboard(
        con, wilayah, isu, portal, tgl_awal, tgl_akhir, granularitas
    )


@st.cache_data(ttl="1h", max_entries=50, show_spinner="Melatih model & deteksi anomali...")
def hitung_analitik(wilayah, isu, portal, tgl_awal, tgl_akhir):
    """Deret harian + peramalan + deteksi anomali untuk kombinasi filter aktif."""
    where = pipeline.filter_ekspresi(wilayah, isu, portal, tgl_awal, tgl_akhir)
    deret = analitik.deret_harian(muat_koneksi(), where)
    return analitik.latih_peramalan(deret), analitik.deteksi_anomali(deret)


con = muat_koneksi()

# --- Sidebar: Filter Interaktif (dibungkus st.form agar eksekusi terkontrol) ---
st.sidebar.header("🔍 Filter Analisis")

semua_isu = pipeline.ambil_daftar_isu(con)
wilayah_opsi = pipeline.ambil_daftar_wilayah(con, 50)
portal_opsi = pipeline.ambil_daftar_portal(con, 20)
tgl_min, tgl_max = pipeline.ambil_rentang_tanggal(con)

with st.sidebar.form("form_filter"):
    wilayah_dipilih = st.multiselect(
        "Wilayah Kab/Kota", options=wilayah_opsi,
        help="Dikosongkan = semua wilayah.",
    )
    isu_dipilih = st.multiselect(
        "Jenis Isu", options=semua_isu, default=semua_isu,
        help="Kategori hasil pencocokan kata kunci pada judul berita.",
    )
    portal_dipilih = st.multiselect(
        "Portal Berita", options=portal_opsi, default=portal_opsi,
    )
    kolom_tgl = st.columns(2)
    tgl_awal = kolom_tgl[0].date_input(
        "Dari", value=max(tgl_min, date(2025, 1, 1)), min_value=tgl_min, max_value=tgl_max,
    )
    tgl_akhir = kolom_tgl[1].date_input(
        "Sampai", value=tgl_max, min_value=tgl_min, max_value=tgl_max,
    )
    granularitas = st.radio(
        "Granularitas Tren", ["harian", "mingguan", "bulanan"], index=0, horizontal=True,
    )
    kirim = st.form_submit_button("Terapkan Filter", use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Data: Berita Politik Indonesia 640K — "
    "640.000 artikel dari 1.003 kab/kota. Hasil pembersihan Tugas 1."
)

# Guard: bila rentang tanggal terbalik, tukar agar kueri tetap valid.
if tgl_awal > tgl_akhir:
    tgl_awal, tgl_akhir = tgl_akhir, tgl_awal

hasil = hitung_dashboard(
    wilayah_dipilih, isu_dipilih, portal_dipilih,
    tgl_awal, tgl_akhir, granularitas,
)
kpi = hasil["kpi"].to_dicts()[0]
total = kpi["total_artikel"]

# --- Judul & Key Metrics ---
st.title("📰 Dashboard Pemantauan Berita Politik & Bencana Indonesia")
st.caption(
    "Produk Data Interaktif — Tugas 2 Analisis Big Data · Muhammad Althof Taqiyyuddin"
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Artikel", format_angka_ringkas(total))
col2.metric("Rata-rata Panjang", f"{(kpi['rata_panjang'] or 0):,.0f} karakter")
col3.metric("Portal Aktif", f"{kpi['jumlah_portal']:,}")
col4.metric("Wilayah Aktif", f"{kpi['jumlah_wilayah']:,}")

if total == 0:
    st.warning("Tidak ada data yang cocok dengan kombinasi filter terpilih.")
    st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Tren Temporal", "📊 Distribusi & Komposisi",
    "🗺️ Peta Wilayah", "📋 Tabel Data", "🤖 Analitik Lanjutan",
])

# --- Tab 1: Tren Temporal ---
with tab1:
    st.subheader(f"Tren Volume Pemberitaan ({granularitas})")
    tren = hasil["tren"].with_columns(
        pl.col("volume").rolling_mean(window_size=7).round(1).alias("ma_7")
    ).to_pandas()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=tren["periode"], y=tren["volume"], mode="lines",
        name="Volume", line=dict(color="#93c5fd", width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=tren["periode"], y=tren["ma_7"], mode="lines",
        name="Rata-rata Bergerak 7", line=dict(color="#1d4ed8", width=2.5),
    ))
    fig.update_layout(
        template="plotly_white", hovermode="x unified", height=420,
        xaxis=dict(title="Periode", rangeslider=dict(visible=True)),
        yaxis_title="Jumlah Artikel",
    )
    st.plotly_chart(fig, use_container_width=True)

# --- Tab 2: Distribusi & Komposisi ---
with tab2:
    st.subheader("Komposisi Jenis Isu")
    per_isu = hasil["per_isu"]
    c1, c2 = st.columns([1, 1])
    with c1:
        fig_bar = px.bar(
            per_isu.to_pandas(), x="jumlah", y="isu", orientation="h",
            color="isu", color_discrete_sequence=PALET,
            labels={"jumlah": "Jumlah Artikel", "isu": "Jenis Isu"},
        )
        fig_bar.update_layout(template="plotly_white", height=420, showlegend=False)
        fig_bar.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, use_container_width=True)
    with c2:
        fig_pie = px.pie(
            per_isu.to_pandas(), names="isu", values="jumlah", hole=0.4,
            color_discrete_sequence=PALET,
        )
        fig_pie.update_layout(template="plotly_white", height=420)
        st.plotly_chart(fig_pie, use_container_width=True)

    st.subheader("Pareto Portal Penerbit (Top 20)")
    pareto = hasil["pareto_portal"].to_pandas()
    fig_pareto = go.Figure()
    fig_pareto.add_bar(
        x=pareto["portal"], y=pareto["jumlah"], name="Jumlah Artikel",
        marker_color="#38bdf8",
    )
    fig_pareto.add_scatter(
        x=pareto["portal"], y=pareto["persen_kumulatif"], name="% Kumulatif",
        mode="lines+markers", yaxis="y2", line=dict(color="#f97316", width=2),
    )
    fig_pareto.update_layout(
        template="plotly_white", height=440,
        yaxis=dict(title="Jumlah Artikel"),
        yaxis2=dict(title="% Kumulatif", overlaying="y", side="right", range=[0, 100]),
        xaxis_tickangle=-45,
    )
    st.plotly_chart(fig_pareto, use_container_width=True)

# --- Tab 3: Peta Wilayah ---
with tab3:
    st.subheader("20 Kab/Kota dengan Pemberitaan Terbanyak")
    wilayah_df = hasil["top_wilayah"].to_pandas()
    fig_wil = px.bar(
        wilayah_df, x="jumlah", y="wilayah", orientation="h",
        color="jumlah", color_continuous_scale="Blues",
        labels={"jumlah": "Jumlah Artikel", "wilayah": "Kab/Kota"},
    )
    fig_wil.update_layout(
        template="plotly_white", height=560, showlegend=False,
        yaxis=dict(categoryorder="total ascending"),
    )
    st.plotly_chart(fig_wil, use_container_width=True)

# --- Tab 4: Tabel Data ---
with tab4:
    st.subheader("1.000 Artikel dengan Judul Terpanjang")
    sampel = hasil["sampel"].to_pandas()
    st.dataframe(sampel, use_container_width=True, height=480)
    st.download_button(
        "⬇️ Unduh Ringkasan CSV",
        data=sampel.to_csv(index=False).encode("utf-8"),
        file_name="ringkasan_berita_terfilter.csv",
        mime="text/csv",
    )

# --- Tab 5: Analitik Lanjutan (peramalan + deteksi anomali) ---
with tab5:
    st.subheader("Peramalan Volume Harian")
    st.caption(
        "Regresi fitur lag (lag-1, lag-7, rata-rata 7 hari) dengan split "
        "kronologis 80% latih / 20% uji. Ramalan 7 hari memakai baseline musiman."
    )
    peramalan, anomali = hitung_analitik(
        wilayah_dipilih, isu_dipilih, portal_dipilih, tgl_awal, tgl_akhir,
    )
    metrik = peramalan["metrik"]
    if metrik is None:
        st.info("Data kurang dari 30 hari pada filter ini — model tidak dilatih.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("RMSE", f"{metrik['rmse']:,.1f}")
        m2.metric("MAE", f"{metrik['mae']:,.1f}")
        m3.metric("sMAPE", f"{metrik['smape']:,.1f}%")
        m4.metric("Latih / Uji", f"{metrik['n_latih']} / {metrik['n_uji']} hari")

        uji = peramalan["uji"].to_pandas()
        fig_uji = go.Figure()
        fig_uji.add_trace(go.Scatter(
            x=uji["tanggal"], y=uji["aktual"], mode="lines", name="Aktual",
            line=dict(color="#1d4ed8", width=2),
        ))
        fig_uji.add_trace(go.Scatter(
            x=uji["tanggal"], y=uji["prediksi"], mode="lines", name="Prediksi",
            line=dict(color="#f97316", width=2, dash="dash"),
        ))
        fig_uji.update_layout(
            template="plotly_white", height=380, hovermode="x unified",
            title="Aktual vs Prediksi pada Data Uji", yaxis_title="Jumlah Artikel",
        )
        st.plotly_chart(fig_uji, use_container_width=True)
        st.caption(
            f"Ramalan 7 hari ke depan (baseline 7 hari terakhir): "
            f"{peramalan['ramalan']['ramalan'][0]:,.0f} artikel/hari."
        )

    st.subheader("Deteksi Hari Anomali")
    st.caption(
        "Isolation Forest (contamination 2%) diuji terhadap label pembanding "
        "z-score |z| ≥ 3."
    )
    metrik_anomali = anomali["metrik"]
    if metrik_anomali is not None:
        a1, a2, a3, a4 = st.columns(4)
        a1.metric("Precision", f"{metrik_anomali['precision']:.2f}")
        a2.metric("Recall", f"{metrik_anomali['recall']:.2f}")
        a3.metric("F1", f"{metrik_anomali['f1']:.2f}")
        a4.metric("Hari Anomali", f"{metrik_anomali['n_anomali']}")

        tabel = anomali["tabel"].to_pandas()
        fig_anomali = go.Figure()
        fig_anomali.add_trace(go.Scatter(
            x=tabel["tanggal"], y=tabel["volume"], mode="lines", name="Volume harian",
            line=dict(color="#64748b", width=1.2),
        ))
        titik = tabel[tabel["anomali"]]
        fig_anomali.add_trace(go.Scatter(
            x=titik["tanggal"], y=titik["volume"], mode="markers", name="Anomali",
            marker=dict(color="#dc2626", size=9, symbol="x"),
        ))
        fig_anomali.update_layout(
            template="plotly_white", height=380, hovermode="x unified",
            yaxis_title="Jumlah Artikel",
        )
        st.plotly_chart(fig_anomali, use_container_width=True)

        with st.expander(f"Lihat {len(titik)} hari anomali"):
            st.dataframe(
                titik[["tanggal", "volume", "z_score"]].sort_values("tanggal"),
                use_container_width=True,
            )
