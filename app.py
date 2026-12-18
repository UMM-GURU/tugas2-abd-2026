import duckdb
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import queries as q
from src import utils as u

# ==============================================================================
# KONFIGURASI HALAMAN
# ==============================================================================
st.set_page_config(
    page_title="Dashboard Analitik Berita Indonesia",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# KONEKSI & CACHING (PERFORMA & MEMORI)
# ==============================================================================


@st.cache_resource
def get_duckdb_connection() -> duckdb.DuckDBPyConnection:
    """Inisialisasi koneksi DuckDB in-memory satu kali dengan dukungan httpfs untuk hf://."""
    con = duckdb.connect()
    try:
        con.execute("INSTALL httpfs; LOAD httpfs;")
    except Exception:
        pass
    return con


@st.cache_data(ttl=3600, show_spinner=False)
def load_filter_options() -> dict:
    con = get_duckdb_connection()
    return q.query_opsi_filter(con)


@st.cache_data(ttl=600, show_spinner=False)
def load_dashboard_data(
    sources: tuple,
    kanals: tuple,
    date_range: tuple,
    keyword: str,
    interval: str,
) -> dict:
    """Memuat seluruh agregasi ringan dari DuckDB secara ter-cache."""
    con = get_duckdb_connection()
    src_list = list(sources) if sources else None
    knl_list = list(kanals) if kanals else None
    dt_range = date_range if date_range and len(date_range) == 2 else None
    kw = keyword.strip() if keyword else None

    kpi = q.query_kpi_berita(con, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw)
    tren = q.query_tren_berita(
        con, interval=interval, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw
    )
    tren_ma = q.hitung_moving_average_polars(tren, col_name="volume_artikel", window_size=7)
    tren_anom = q.deteksi_anomali_iqr_polars(tren_ma, col_name="volume_artikel", multiplier=1.5)

    portal = q.query_perbandingan_portal(
        con, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw, top_n=15
    )
    kanal = q.query_distribusi_kanal(
        con, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw, top_n=10
    )
    heatmap = q.query_heatmap_waktu_publikasi(
        con, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw
    )
    sampel = q.query_sampel_artikel(
        con, sources=src_list, kanals=knl_list, date_range=dt_range, keyword=kw, limit=100
    )

    return {
        "kpi": kpi,
        "tren": tren_anom,
        "portal": portal,
        "kanal": kanal,
        "heatmap": heatmap,
        "sampel": sampel,
    }


@st.cache_data(ttl=3600, show_spinner=False)
def load_model_metrics() -> dict:
    return u.muat_metrik_model("docs/model_metrics.json")


# ==============================================================================
# HEADER & SIDEBAR FILTER (MINIMAL 3 WIDGET INTERAKTIF)
# ==============================================================================
st.title("📰 Dashboard Analitik Berita Indonesia")
st.caption(
    "Produk data skala besar berbasis DuckDB, Polars, dan HuggingFace Parquet "
    "(`RevaTrisdianto/indonesian-news-clean`). Seluruh agregasi dijalankan di sisi backend."
)

opsi = load_filter_options()
min_tgl = opsi["min_date"]
max_tgl = opsi["max_date"]

with st.sidebar:
    st.header("🔍 Filter Eksplorasi")

    # Widget 1: Multiselect Portal Media
    selected_sources = st.multiselect(
        "Portal Media",
        options=opsi["sources"],
        default=[],
        placeholder="Semua portal media",
    )

    # Widget 2: Multiselect Kanal / Rubrik
    selected_kanals = st.multiselect(
        "Kanal / Rubrik",
        options=opsi["kanals"],
        default=[],
        placeholder="Semua kanal berita",
    )

    # Widget 3: Date Range Picker
    selected_dates = st.date_input(
        "Rentang Tanggal Publikasi",
        value=(min_tgl, max_tgl),
        min_value=min_tgl,
        max_value=max_tgl,
    )

    # Widget 4: Pencarian Kata Kunci Judul
    keyword_input = st.text_input(
        "Cari Kata Kunci Judul",
        value="",
        placeholder="Misal: ekonomi, pemilu, teknologi...",
    )

    # Widget 5: Interval Agregasi Tren
    interval_opsi = st.radio(
        "Granularitas Tren Waktu",
        options=["DAY", "WEEK", "MONTH"],
        index=0,
        horizontal=True,
    )

    st.divider()
    st.info(
        "💡 **Tips Performa:** Data mentah (700+ MB) tidak dimuat langsung. "
        "Aplikasi membaca Parquet terkompresi (~7,4 MB) dengan cache aktif."
    )

# Normalisasi rentang tanggal jika user baru memilih 1 tanggal
if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    date_range_param = (str(selected_dates[0]), str(selected_dates[1]))
elif isinstance(selected_dates, tuple) and len(selected_dates) == 1:
    date_range_param = (str(selected_dates[0]), str(selected_dates[0]))
else:
    date_range_param = (str(min_tgl), str(max_tgl))

# ==============================================================================
# PEMUATAN DATA & PENANGANAN HASIL KOSONG
# ==============================================================================
data = load_dashboard_data(
    sources=tuple(selected_sources),
    kanals=tuple(selected_kanals),
    date_range=date_range_param,
    keyword=keyword_input,
    interval=interval_opsi,
)

kpi_df = data["kpi"]
total_artikel = int(kpi_df["total_artikel"][0] or 0)

if total_artikel == 0:
    st.warning(
        "Tidak ada artikel berita yang cocok dengan kombinasi filter saat ini. "
        "Silakan longgarkan filter **Portal Media**, **Kanal**, **Rentang Tanggal**, atau **Kata Kunci** di sidebar."
    )
    st.stop()

# ==============================================================================
# BARIS KARTU KPI (st.metric)
# ==============================================================================
total_portal = int(kpi_df["total_portal"][0] or 0)
rata_kata = float(kpi_df["rata_kata"][0] or 0.0)
puncak_harian = int(kpi_df["puncak_harian"][0] or 0)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Artikel Terfilter", u.format_angka_ringkas(total_artikel))
k2.metric("Jumlah Portal Aktif", f"{total_portal} portal")
k3.metric("Rata-rata Panjang Artikel", f"{rata_kata:.1f} kata")
k4.metric("Puncak Publikasi Harian", u.format_angka_ringkas(puncak_harian))

st.divider()

# ==============================================================================
# TAB VISUALISASI & NARASI INSIGHT (6 GRAFIK, 5 JENIS, 6 NARASI)
# ==============================================================================
tab_tren, tab_media, tab_pola, tab_model = st.tabs([
    "📈 Tren & Anomali Waktu",
    "🏢 Komparasi Portal & Kanal",
    "🕒 Pola Jam & Sampel Artikel",
    "🤖 Evaluasi Model & Ringkasan Insight",
])

# ------------------------------------------------------------------------------
# TAB 1: TREN & ANOMALI WAKTU
# ------------------------------------------------------------------------------
with tab_tren:
    st.subheader("Tren Volume Publikasi & Deteksi Lonjakan")
    tren_pd = data["tren"].to_pandas()

    # GRAFIK 1: Line + Scatter Anomaly Chart (Dark Mode Emerald)
    fig_tren = go.Figure()
    fig_tren.add_trace(
        go.Scatter(
            x=tren_pd["periode_waktu"],
            y=tren_pd["volume_artikel"],
            mode="lines",
            name="Volume Artikel",
            line=dict(color="#10B981", width=2.5),
            fill="tozeroy",
            fillcolor="rgba(16, 185, 129, 0.15)",
        )
    )
    fig_tren.add_trace(
        go.Scatter(
            x=tren_pd["periode_waktu"],
            y=tren_pd["ma_7d"],
            mode="lines",
            name="Moving Average (7 periode)",
            line=dict(color="#F59E0B", width=2, dash="dash"),
        )
    )
    outliers_pd = tren_pd[tren_pd["is_outlier"]]
    if not outliers_pd.empty:
        fig_tren.add_trace(
            go.Scatter(
                x=outliers_pd["periode_waktu"],
                y=outliers_pd["volume_artikel"],
                mode="markers",
                name="Lonjakan Anomali (IQR)",
                marker=dict(color="#EF4444", size=9, symbol="diamond"),
            )
        )
    fig_tren.update_layout(
        title="Tren Volume Publikasi Berita dan Titik Anomali",
        xaxis_title="Periode Waktu",
        yaxis_title="Jumlah Artikel",
        hovermode="x unified",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=420,
    )
    st.plotly_chart(fig_tren, use_container_width=True)

    # Insight 1
    jml_anomali = len(outliers_pd)
    if not tren_pd.empty:
        idx_max = tren_pd["volume_artikel"].idxmax()
        tgl_max = str(tren_pd.loc[idx_max, "periode_waktu"])[:10]
        vol_max = int(tren_pd.loc[idx_max, "volume_artikel"])
        st.markdown(
            f"**Insight 1 (Dinamika Publikasi & Lonjakan):** Berdasarkan filter aktif, puncak volume publikasi "
            f"terjadi pada periode **{tgl_max}** dengan **{vol_max:,}** artikel. Metode IQR mendeteksi "
            f"**{jml_anomali} titik anomali** yang umumnya bertepatan dengan peristiwa besar nasional atau "
            f"lonjakan siklus pemberitaan."
        )

    # GRAFIK 2: Bar Chart Rata-rata Panjang Artikel per Periode
    fig_kata_tren = px.bar(
        tren_pd,
        x="periode_waktu",
        y="rata_kata",
        title="Rata-rata Panjang Artikel per Periode Waktu",
        labels={"periode_waktu": "Periode Waktu", "rata_kata": "Rata-rata Jumlah Kata"},
        color_discrete_sequence=["#10B981"],
        template="plotly_dark",
    )
    fig_kata_tren.update_layout(
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_kata_tren, use_container_width=True)

    # Insight 2
    st.markdown(
        f"**Insight 2 (Konsistensi Kedalaman Artikel):** Rata-rata panjang artikel pada periode terpilih "
        f"berada di kisaran **{rata_kata:.1f} kata**. Stabilitas tinggi pada grafik ini menunjukkan bahwa "
        f"standar penulisan berita di portal-portal besar cenderung seragam meskipun volume harian berubah."
    )

# ------------------------------------------------------------------------------
# TAB 2: KOMPARASI PORTAL & KANAL
# ------------------------------------------------------------------------------
with tab_media:
    portal_pd = data["portal"].to_pandas()
    kanal_pd = data["kanal"].to_pandas()

    col_left, col_right = st.columns(2)

    with col_left:
        # GRAFIK 3: Horizontal Bar Chart Produktivitas Portal
        fig_portal = px.bar(
            portal_pd.sort_values("total_artikel", ascending=True),
            x="total_artikel",
            y="source",
            orientation="h",
            title="Top Portal Media Berdasarkan Total Artikel",
            labels={"total_artikel": "Jumlah Artikel", "source": "Portal Media"},
            color="rata_kata",
            color_continuous_scale="Tealgrn",
            template="plotly_dark",
        )
        fig_portal.update_layout(
            height=430,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_portal, use_container_width=True)

    with col_right:
        # GRAFIK 4: Donut Chart Distribusi Kanal
        fig_kanal = px.pie(
            kanal_pd,
            values="jumlah_artikel",
            names="kanal",
            title="Proporsi Berita Berdasarkan Kanal / Rubrik",
            hole=0.45,
            color_discrete_sequence=px.colors.qualitative.Pastel,
            template="plotly_dark",
        )
        fig_kanal.update_traces(textposition="inside", textinfo="percent+label")
        fig_kanal.update_layout(
            height=430,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_kanal, use_container_width=True)

    # Insight 3
    if not portal_pd.empty and not kanal_pd.empty:
        top_portal_nama = portal_pd.iloc[0]["source"]
        top_portal_jml = int(portal_pd.iloc[0]["total_artikel"])
        top_kanal_nama = kanal_pd.iloc[0]["kanal"]
        top_kanal_pct = float(kanal_pd.iloc[0]["persentase"])
        st.markdown(
            f"**Insight 3 (Dominasi Portal & Kanal):** Portal **`{top_portal_nama}`** menjadi kontributor "
            f"terbesar dengan **{top_portal_jml:,} artikel**. Dari sisi rubrik, kanal **`{top_kanal_nama}`** "
            f"mendominasi pemberitaan sebesar **{top_kanal_pct:.1f}%** dari total populasi terfilter."
        )

    # GRAFIK 5: Scatter / Bubble Chart Produktivitas vs Kedalaman Artikel
    fig_scatter = px.scatter(
        portal_pd,
        x="total_artikel",
        y="rata_kata",
        size="max_kata",
        color="source",
        hover_name="source",
        title="Hubungan Produktivitas Portal vs Rata-rata Panjang Artikel",
        labels={
            "total_artikel": "Total Artikel (Produktivitas)",
            "rata_kata": "Rata-rata Jumlah Kata (Kedalaman)",
            "max_kata": "Kata Maksimum",
        },
        size_max=45,
        template="plotly_dark",
    )
    fig_scatter.update_layout(
        height=400,
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Insight 4
    st.markdown(
        "**Insight 4 (Strategi Redaksi — Cepat vs Mendalam):** Portal yang berada di sisi kanan bawah grafik "
        "scatter mengutamakan kecepatan publikasi (*breaking news*) dengan artikel lebih singkat, sedangkan "
        "portal di bagian atas cenderung menyajikan liputan lebih panjang atau analitis."
    )

# ------------------------------------------------------------------------------
# TAB 3: POLA JAM & SAMPEL ARTIKEL
# ------------------------------------------------------------------------------
with tab_pola:
    hm_pd = data["heatmap"].to_pandas()
    nama_hari = {0: "Minggu", 1: "Senin", 2: "Selasa", 3: "Rabu", 4: "Kamis", 5: "Jumat", 6: "Sabtu"}
    if not hm_pd.empty:
        hm_pd["hari"] = hm_pd["hari_ke"].map(nama_hari)
        pivot_hm = (
            hm_pd.pivot_table(index="hari", columns="jam", values="volume_artikel", fill_value=0)
            .reindex(["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"], fill_value=0)
        )

        # GRAFIK 6: Heatmap Hari x Jam Publikasi
        fig_hm = px.imshow(
            pivot_hm,
            labels=dict(x="Jam Publikasi (WIB/UTC)", y="Hari", color="Volume Artikel"),
            title="Heatmap Pola Publikasi Berita (Hari vs Jam)",
            color_continuous_scale="Viridis",
            aspect="auto",
            template="plotly_dark",
        )
        fig_hm.update_layout(
            height=380,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_hm, use_container_width=True)

        # Insight 5
        st.markdown(
            "**Insight 5 (Siklus Jam Sibuk Redaksi):** Heatmap memperlihatkan konsentrasi publikasi tertinggi "
            "pada jam kerja aktif dan hari kerja (Senin–Jumat), yang mencerminkan jadwal kerja ruang redaksi "
            "serta puncak konsumsi berita harian masyarakat."
        )

    st.subheader("Pratinjau Artikel Terfilter (Maksimal 100 Baris Terbaru)")
    sampel_pd = data["sampel"].to_pandas()
    st.dataframe(
        sampel_pd,
        use_container_width=True,
        hide_index=True,
        column_config={
            "url": st.column_config.LinkColumn("Tautan Asli", display_text="Buka Artikel"),
            "jumlah_kata": st.column_config.NumberColumn("Jumlah Kata", format="%d"),
        },
    )

# ------------------------------------------------------------------------------
# TAB 4: EVALUASI MODEL & RINGKASAN INSIGHT
# ------------------------------------------------------------------------------
with tab_model:
    st.subheader("Evaluasi Model Deteksi Anomali Lonjakan Volume Berita")
    metrik = load_model_metrics()

    if metrik:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Precision", f"{metrik.get('precision', 0):.2f}", "True Positive Rate")
        m2.metric("Recall", f"{metrik.get('recall', 0):.2f}", "Sensitivity / Coverage")
        m3.metric("F1-Score", f"{metrik.get('f1_score', 0):.2f}", "Harmonic Mean")
        m4.metric("Ambang P95 Harian", f"{metrik.get('ambang_p95_harian', 0):,.0f}", "artikel / hari")

        st.markdown("#### Detail Parameter & Hasil Deteksi")
        detail_df = {
            "Parameter": [
                "Nama Model",
                "Total Artikel Bersih",
                "Ukuran Dataset Parquet",
                "Ambang Batas P95",
                "True Positives (TP)",
                "False Positives (FP)",
                "False Negatives (FN)",
            ],
            "Nilai": [
                str(metrik.get("model", "-")),
                f"{metrik.get('total_baris_bersih', 0):,} berita",
                f"{metrik.get('ukuran_parquet_mb', 0):.2f} MB",
                f"{metrik.get('ambang_p95_harian', 0):,} artikel / hari",
                f"{metrik.get('true_positive', 0)}",
                f"{metrik.get('false_positive', 0)}",
                f"{metrik.get('false_negative', 0)}",
            ],
        }
        st.dataframe(detail_df, use_container_width=True, hide_index=True)

        # Insight 6 (Hasil Model)
        st.info(
            f"**Insight 6 (Evaluasi Model Analitik Lanjutan):** Model *{metrik.get('model', 'Rolling Z-Score')}* "
            f"mencapai **F1-Score {metrik.get('f1_score', 0):.2f}** terhadap lonjakan ekstrem persentil ke-95 "
            f"({metrik.get('true_positive', 0)} *True Positive*, {metrik.get('false_positive', 0)} *False Positive*, "
            f"dan {metrik.get('false_negative', 0)} *False Negative*). Nilai ini menunjukkan bahwa lonjakan berita "
            f"tidak selalu simetris terhadap rata-rata 14 hari terakhir sehingga ambang batas dinamis dapat "
            f"ditingkatkan lebih lanjut dengan fitur musiman mingguan."
        )
    else:
        st.info("File `docs/model_metrics.json` belum ditemukan. Jalankan `python scripts/build_dataset.py` terlebih dahulu.")