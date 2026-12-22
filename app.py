"""Dashboard Analitik Isu Nasional Indonesia (Berita Politik & Bencana).

Produk Data Interaktif — Tugas 2 Analisis Big Data.
Backend: DuckDB berparameter (`?`) via `src/queries.py` (membaca langsung dari
HuggingFace Datasets `hf://` dengan Parquet column pruning) + Polars.
Frontend: Streamlit + Plotly.
"""
from __future__ import annotations

from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analitik, queries
from src.utils import format_angka_ringkas

st.set_page_config(
    page_title="Dashboard Analitik Isu Nasional Indonesia",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALET = px.colors.qualitative.Set2


@st.cache_resource(show_spinner="Menyiapkan koneksi data DuckDB (hf://)...")
def muat_koneksi():
    """Buka satu koneksi DuckDB untuk seluruh sesi (dibuat sekali per proses)."""
    return queries.buat_koneksi()


@st.cache_data(ttl="1h", max_entries=100, show_spinner="Menghitung agregat...")
def hitung_dashboard(wilayah, isu, portal, tgl_awal, tgl_akhir, granularitas):
    """Agregasi DuckDB berparameter untuk satu kombinasi filter."""
    con = muat_koneksi()
    return queries.ambil_ringkasan_dashboard(
        con, wilayah, isu, portal, tgl_awal, tgl_akhir, granularitas
    )


@st.cache_data(ttl="1h", max_entries=50, show_spinner="Melatih model & deteksi anomali...")
def hitung_analitik(wilayah, isu, portal, tgl_awal, tgl_akhir):
    """Deret harian padat + peramalan lag + deteksi anomali untuk filter aktif."""
    where, params = queries.bangun_filter_sql(wilayah, isu, portal, tgl_awal, tgl_akhir)
    deret = analitik.deret_harian(muat_koneksi(), where, params)
    return len(deret), analitik.latih_peramalan(deret), analitik.deteksi_anomali(deret)


con = muat_koneksi()

# --- Sidebar: Filter Interaktif (dibungkus st.form agar eksekusi terkontrol) ---
st.sidebar.header("🔍 Filter Analisis")

semua_isu = queries.ambil_daftar_isu(con)
wilayah_opsi = queries.ambil_daftar_wilayah(con, 50)
portal_opsi = queries.ambil_daftar_portal(con, 20)
tgl_min, tgl_max = queries.ambil_rentang_tanggal(con)

with st.sidebar.form("form_filter"):
    wilayah_dipilih = st.multiselect(
        "Wilayah Kab/Kota",
        options=wilayah_opsi,
        help="Dikosongkan = semua wilayah (1.003 kab/kota).",
    )
    isu_dipilih = st.multiselect(
        "Jenis Isu",
        options=semua_isu,
        default=semua_isu,
        help="Kategori hasil pencocokan kata kunci pada judul berita.",
    )
    portal_dipilih = st.multiselect(
        "Portal Berita (Top 20)",
        options=portal_opsi,
        default=[],
        help="Dikosongkan = semua portal (4.959 portal). Pilih untuk menyaring portal tertentu.",
    )
    kolom_tgl = st.columns(2)
    tgl_awal = kolom_tgl[0].date_input(
        "Dari",
        value=max(tgl_min, date(2025, 1, 1)),
        min_value=tgl_min,
        max_value=tgl_max,
    )
    tgl_akhir = kolom_tgl[1].date_input(
        "Sampai",
        value=tgl_max,
        min_value=tgl_min,
        max_value=tgl_max,
    )
    granularitas = st.radio(
        "Granularitas Tren",
        ["harian", "mingguan", "bulanan"],
        index=0,
        horizontal=True,
    )
    st.form_submit_button("Terapkan Filter", use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Sumber: Parquet 640.000 artikel (542,4 MB) di HuggingFace Datasets "
    "(`althof/tugas2-data`), dibaca DuckDB lewat `hf://`."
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
st.title("📰 Dashboard Analitik Isu Nasional Indonesia")
st.caption(
    "Produk Data Interaktif — Tugas 2 Analisis Big Data · "
    "Muhammad Althof Taqiyyuddin (202310370311023)"
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Artikel", format_angka_ringkas(total))
col2.metric("Rata-rata Panjang Judul", f"{(kpi['rata_panjang_judul'] or 0):,.1f} karakter")
col3.metric("Portal Aktif", f"{kpi['jumlah_portal']:,}")
col4.metric("Wilayah Aktif", f"{kpi['jumlah_wilayah']:,}")

if total == 0:
    st.warning("Tidak ada data yang cocok dengan kombinasi filter terpilih. Silakan longgarkan filter.")
    st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Tren Temporal",
    "📊 Distribusi & Komposisi",
    "🗺️ Peta Wilayah",
    "🤖 Analitik Lanjutan",
    "📋 Tabel Data",
])

# --- Tab 1: Tren Temporal ---
with tab1:
    st.subheader(f"Tren Volume Pemberitaan ({granularitas.capitalize()})")
    tren_pl = queries.hitung_moving_average_polars(hasil["tren"], col_name="volume", window_size=7)
    tren = tren_pl.to_pandas()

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
        title=f"Dinamika Volume Berita ({granularitas.capitalize()}) & MA-7",
        template="plotly_white",
        hovermode="x unified",
        height=430,
        xaxis=dict(title="Periode", rangeslider=dict(visible=True)),
        yaxis_title="Jumlah Artikel",
    )
    st.plotly_chart(fig, use_container_width=True)

    baris_puncak = tren.loc[tren["volume"].idxmax()]
    rata_vol = tren["volume"].mean()
    tgl_puncak = str(baris_puncak["periode"])[:10]
    st.info(
        f"**Insight Tren Temporal:** Pada rentang terpilih terdapat **{len(tren):,} periode "
        f"{granularitas}** dengan rata-rata **{rata_vol:,.0f} artikel/periode**. "
        f"Puncak pemberitaan tercatat pada **{tgl_puncak}** sebanyak "
        f"**{int(baris_puncak['volume']):,} artikel**. Garis biru tebal (**MA-7**) membantu "
        "membedakan tren penguatan jangka menengah dari fluktuasi harian sesaat."
    )

# --- Tab 2: Distribusi & Komposisi ---
with tab2:
    st.subheader("Komposisi Jenis Isu")
    per_isu = hasil["per_isu"]
    per_isu_pd = per_isu.to_pandas()

    c1, c2 = st.columns([1, 1])
    with c1:
        fig_bar = px.bar(
            per_isu_pd, x="jumlah", y="isu", orientation="h",
            color="isu", color_discrete_sequence=PALET,
            title="Jumlah Artikel per Kategori Isu",
            labels={"jumlah": "Jumlah Artikel", "isu": "Jenis Isu"},
        )
        fig_bar.update_layout(
            template="plotly_white",
            height=420,
            showlegend=False,
            xaxis_title="Jumlah Artikel",
            yaxis_title="Jenis Isu",
        )
        fig_bar.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, use_container_width=True)
    with c2:
        fig_pie = px.pie(
            per_isu_pd, names="isu", values="jumlah", hole=0.4,
            color_discrete_sequence=PALET,
            title="Proporsi Pemberitaan per Kategori Isu",
        )
        fig_pie.update_layout(template="plotly_white", height=420)
        st.plotly_chart(fig_pie, use_container_width=True)

    isu_teratas = per_isu_pd.iloc[0]
    non_lainnya = per_isu_pd[per_isu_pd["isu"] != "Lainnya"]
    if not non_lainnya.empty:
        isu_utama = non_lainnya.iloc[0]
        teks_isu_utama = (
            f"Di antara kategori isu spesifik (di luar *Lainnya*), **{isu_utama['isu']}** "
            f"menempati urutan pertama dengan **{int(isu_utama['jumlah']):,} artikel "
            f"({isu_utama['persen']:.1f}%)**."
        )
    else:
        teks_isu_utama = ""
    st.info(
        f"**Insight Komposisi Isu:** Kategori **{isu_teratas['isu']}** menyumbang bagian terbesar "
        f"(**{int(isu_teratas['jumlah']):,} artikel** atau **{isu_teratas['persen']:.1f}%** dari "
        f"total terfilter). {teks_isu_utama}"
    )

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
        title="Konsentrasi Pemberitaan pada 20 Portal Teratas (Kurva Pareto)",
        template="plotly_white",
        height=440,
        xaxis_title="Domain Portal Berita",
        yaxis=dict(title="Jumlah Artikel"),
        yaxis2=dict(title="% Kumulatif", overlaying="y", side="right", range=[0, 105]),
        xaxis_tickangle=-45,
    )
    st.plotly_chart(fig_pareto, use_container_width=True)

    if len(pareto) >= 2:
        p1, p2 = pareto.iloc[0], pareto.iloc[1]
        st.info(
            f"**Insight Konsentrasi Portal (Pareto):** Di dalam 20 portal teratas, "
            f"**`{p1['portal']}`** memimpin dengan **{int(p1['jumlah']):,} artikel ({p1['persen']:.1f}%)**, "
            f"diikuti **`{p2['portal']}`** (**{int(p2['jumlah']):,} artikel / {p2['persen']:.1f}%**). "
            f"Dua portal teratas saja sudah menutup **{p2['persen_kumulatif']:.1f}%** pangsa top-20 portal."
        )
    elif len(pareto) == 1:
        p1 = pareto.iloc[0]
        st.info(
            f"**Insight Portal:** Filter aktif berfokus pada portal **`{p1['portal']}`** "
            f"dengan **{int(p1['jumlah']):,} artikel**."
        )

# --- Tab 3: Peta Wilayah ---
with tab3:
    st.subheader("20 Kab/Kota dengan Pemberitaan Terbanyak")
    wilayah_df = hasil["top_wilayah"].to_pandas()
    if wilayah_df.empty:
        st.warning("Tidak ada metadata kab/kota pada kombinasi filter ini.")
    else:
        fig_wil = px.bar(
            wilayah_df, x="jumlah", y="wilayah", orientation="h",
            color="jumlah", color_continuous_scale="Blues",
            title="Peringkat 20 Kabupaten/Kota Paling Banyak Diberitakan",
            labels={"jumlah": "Jumlah Artikel", "wilayah": "Kabupaten/Kota"},
        )
        fig_wil.update_layout(
            template="plotly_white",
            height=560,
            showlegend=False,
            xaxis_title="Jumlah Artikel",
            yaxis_title="Kabupaten/Kota",
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig_wil, use_container_width=True)

        top3 = ", ".join(
            f"**{r['wilayah']}** ({int(r['jumlah']):,})"
            for _, r in wilayah_df.head(3).iterrows()
        )
        st.info(
            f"**Insight Sebaran Wilayah:** Dari **{kpi['jumlah_wilayah']:,} kabupaten/kota aktif**, "
            f"tiga wilayah dengan intensitas pemberitaan tertinggi adalah {top3}. "
            "Konsentrasi tinggi di kota besar mencerminkan rapatnya jaringan redaksi lokal di daerah tersebut."
        )

# --- Tab 4: Analitik Lanjutan (Peramalan + Deteksi Anomali) ---
with tab4:
    st.subheader("Peramalan Volume Harian")
    st.caption(
        "Regresi fitur lag (`lag-1`, `lag-7`, rata-rata 7 hari) pada blok kalender terpadat "
        "dengan split kronologis 80% latih / 20% uji. Ramalan 7 hari ke depan memakai baseline musiman."
    )
    n_hari_padat, peramalan, anomali = hitung_analitik(
        wilayah_dipilih, isu_dipilih, portal_dipilih, tgl_awal, tgl_akhir,
    )
    metrik = peramalan["metrik"]
    if metrik is None:
        st.info(
            f"Data blok padat kurang dari 30 hari ({n_hari_padat} hari) pada filter ini — "
            "model peramalan tidak dilatih agar evaluasi tetap valid."
        )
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
            template="plotly_white",
            height=380,
            hovermode="x unified",
            title="Evaluasi Peramalan: Volume Aktual vs Prediksi pada Data Uji",
            xaxis_title="Tanggal",
            yaxis_title="Jumlah Artikel",
        )
        st.plotly_chart(fig_uji, use_container_width=True)

        ramalan_harian = peramalan["ramalan"]["ramalan"][0]
        st.info(
            f"**Insight Peramalan Volume:** Pada blok kalender terpadat (**{n_hari_padat} hari**), "
            f"model regresi lag mencatat **RMSE {metrik['rmse']:,.1f}**, **MAE {metrik['mae']:,.1f}**, "
            f"dan **sMAPE {metrik['smape']:,.1f}%** pada {metrik['n_uji']} hari uji. "
            f"Baseline proyeksi 7 hari ke depan berada di sekitar **{ramalan_harian:,.0f} artikel/hari**. "
            "Galat relatif yang masih cukup besar mencerminkan lonjakan volume tajam yang sulit ditangkap model linear sederhana."
        )

    st.subheader("Deteksi Hari Anomali")
    st.caption(
        "Isolation Forest (2 fitur: `volume` harian & `z-score` robust median-7/MAD, "
        "contamination 2%) dievaluasi terhadap label pembanding ambang z-score adaptif."
    )
    metrik_anomali = anomali["metrik"]
    if metrik_anomali is None:
        st.info("Data kurang dari 30 hari — deteksi anomali dilewati.")
    else:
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
            template="plotly_white",
            height=380,
            hovermode="x unified",
            title="Deteksi Hari Anomali Volume Berita (Isolation Forest)",
            xaxis_title="Tanggal",
            yaxis_title="Jumlah Artikel",
        )
        st.plotly_chart(fig_anomali, use_container_width=True)

        if not titik.empty:
            puncak_anom = titik.loc[titik["z_score"].abs().idxmax()]
            tgl_anom = str(puncak_anom["tanggal"])[:10]
            st.info(
                f"**Insight Deteksi Anomali:** Model menandai **{metrik_anomali['n_anomali']} hari anomali** "
                f"dengan **Precision {metrik_anomali['precision']:.2f}**, **Recall {metrik_anomali['recall']:.2f}**, "
                f"dan **F1 {metrik_anomali['f1']:.2f}** terhadap {metrik_anomali['n_label']} label pembanding z-score robust. "
                f"Deviasi paling ekstrem terjadi pada **{tgl_anom}** "
                f"(**{int(puncak_anom['volume']):,} artikel**, `z = {puncak_anom['z_score']:.2f}`)."
            )

        with st.expander(f"Lihat {len(titik)} hari anomali"):
            st.dataframe(
                titik[["tanggal", "volume", "z_score"]].sort_values("tanggal"),
                use_container_width=True,
            )

# --- Tab 5: Tabel Data ---
with tab5:
    st.subheader("1.000 Artikel dengan Judul Terpanjang")
    sampel = hasil["sampel"].to_pandas()
    st.caption(
        f"Menampilkan {len(sampel):,} artikel teratas (diurutkan menurut panjang judul) "
        f"dari total {total:,} artikel pada filter aktif."
    )
    st.dataframe(sampel, use_container_width=True, height=480)
    st.download_button(
        "⬇️ Unduh Ringkasan CSV",
        data=sampel.to_csv(index=False).encode("utf-8"),
        file_name="ringkasan_berita_terfilter.csv",
        mime="text/csv",
    )
