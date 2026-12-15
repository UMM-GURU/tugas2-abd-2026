import duckdb
import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import queries as q
from src.utils import format_angka_ringkas, muat_metrik_model

# Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="Dashboard Analitik Berita Indonesia",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📊 Dashboard Analitik Ekosistem Berita Indonesia")
st.markdown(
    "Produk Data Interaktif — Tugas 2 Kuliah Analisis Big Data "
    "(`RevaTrisdianto/indonesian-news-clean`)"
)


# --- Koneksi & Caching Query Engine DuckDB ---
@st.cache_resource
def get_duckdb_connection() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("INSTALL httpfs; LOAD httpfs;")
    except Exception:
        pass
    return con


@st.cache_data(ttl=3600, show_spinner="Memuat daftar filter dari DuckDB...")
def load_opsi_filter() -> dict:
    con = get_duckdb_connection()
    return q.query_opsi_filter(con)


@st.cache_data(ttl=1800, show_spinner="Menjalankan agregasi DuckDB...")
def load_and_aggregate_data(
    sources: tuple[str, ...],
    kanals: tuple[str, ...],
    start_date: str,
    end_date: str,
    keyword: str,
    interval: str,
    window_ma: int,
) -> dict:
    con = get_duckdb_connection()
    src_list = list(sources) if sources else None
    kanal_list = list(kanals) if kanals else None
    date_range = (start_date, end_date)
    kw = keyword.strip() if keyword else None

    df_kpi = q.query_kpi_berita(
        con, sources=src_list, kanals=kanal_list, date_range=date_range, keyword=kw
    )
    df_tren = q.query_tren_berita(
        con,
        interval=interval,
        sources=src_list,
        kanals=kanal_list,
        date_range=date_range,
        keyword=kw,
    )
    df_tren = q.hitung_moving_average_polars(
        df_tren, col_name="volume_artikel", window_size=window_ma
    )
    df_tren = q.deteksi_anomali_iqr_polars(df_tren, col_name="volume_artikel")

    df_portal = q.query_perbandingan_portal(
        con, sources=src_list, kanals=kanal_list, date_range=date_range, keyword=kw, top_n=12
    )
    df_kanal = q.query_distribusi_kanal(
        con, sources=src_list, kanals=kanal_list, date_range=date_range, keyword=kw, top_n=10
    )
    df_heatmap = q.query_heatmap_waktu_publikasi(
        con, sources=src_list, kanals=kanal_list, date_range=date_range, keyword=kw
    )
    df_sampel = q.query_sampel_artikel(
        con, sources=src_list, kanals=kanal_list, date_range=date_range, keyword=kw, limit=100
    )

    return {
        "kpi": df_kpi,
        "tren": df_tren,
        "portal": df_portal,
        "kanal": df_kanal,
        "heatmap": df_heatmap,
        "sampel": df_sampel,
    }


try:
    opsi = load_opsi_filter()
except Exception as exc:
    st.error(f"Gagal menghubungkan dataset Parquet: {exc}")
    st.stop()

# --- Sidebar Filters (4+ Kontrol Interaktif) ---
st.sidebar.header("🔍 Filter Analisis")

daftar_portal = opsi["sources"]
portal_terpilih = st.sidebar.multiselect(
    "1. Pilih Portal Media:",
    options=daftar_portal,
    default=daftar_portal[:5] if len(daftar_portal) >= 5 else daftar_portal,
)

daftar_kanal = opsi["kanals"]
kanal_terpilih = st.sidebar.multiselect(
    "2. Pilih Rubrik / Kanal:",
    options=daftar_kanal,
    default=[],
    placeholder="Semua kanal berita",
)

min_tgl, max_tgl = opsi["min_date"], opsi["max_date"]
rentang_tgl = st.sidebar.date_input(
    "3. Rentang Tanggal Publikasi:",
    value=(min_tgl, max_tgl),
    min_value=min_tgl,
    max_value=max_tgl,
)
if isinstance(rentang_tgl, tuple) and len(rentang_tgl) == 2:
    start_str, end_str = str(rentang_tgl[0]), str(rentang_tgl[1])
else:
    start_str, end_str = str(min_tgl), str(max_tgl)

kata_kunci = st.sidebar.text_input(
    "4. Kata Kunci Judul:",
    value="",
    placeholder="Contoh: ekonomi, pemilu, teknologi...",
)

st.sidebar.divider()
interval_opsi = st.sidebar.selectbox(
    "5. Interval Tren Waktu:",
    options=["Harian (DAY)", "Mingguan (WEEK)", "Bulanan (MONTH)"],
    index=2,
)
interval_sql = interval_opsi.split("(")[1].replace(")", "")

window_ma = st.sidebar.slider(
    "6. Jendela Moving Average:",
    min_value=2,
    max_value=14,
    value=3,
)

# Eksekusi Kueri Berparameter di DuckDB
data = load_and_aggregate_data(
    sources=tuple(portal_terpilih),
    kanals=tuple(kanal_terpilih),
    start_date=start_str,
    end_date=end_str,
    keyword=kata_kunci,
    interval=interval_sql,
    window_ma=window_ma,
)

df_kpi: pl.DataFrame = data["kpi"]
df_tren: pl.DataFrame = data["tren"]
df_portal: pl.DataFrame = data["portal"]
df_kanal: pl.DataFrame = data["kanal"]
df_heatmap: pl.DataFrame = data["heatmap"]
df_sampel: pl.DataFrame = data["sampel"]

total_artikel = int(df_kpi["total_artikel"][0]) if not df_kpi.is_empty() else 0
total_portal = int(df_kpi["total_portal"][0]) if not df_kpi.is_empty() else 0
rata_kata = float(df_kpi["rata_kata"][0]) if not df_kpi.is_empty() else 0.0
puncak_harian = int(df_kpi["puncak_harian"][0]) if not df_kpi.is_empty() else 0

# --- KPI Metric Cards ---
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Artikel Terfilter", format_angka_ringkas(total_artikel), f"{total_artikel:,} berita")
col2.metric("Portal Media Aktif", f"{total_portal}")
col3.metric("Rata-rata Panjang Kata", f"{rata_kata:.1f} kata")
col4.metric("Puncak Publikasi Harian", format_angka_ringkas(puncak_harian))

# --- Tab Layout (Mengikuti Struktur Template Dosen) ---
tab1, tab2, tab3 = st.tabs(
    ["📈 Analisis Temporal", "📊 Distribusi & Komposisi", "📋 Tabel Data & Model"]
)

with tab1:
    st.subheader("Tren Volume Publikasi dan Rata-rata Bergerak (Moving Average)")
    if total_artikel > 0 and not df_tren.is_empty():
        tren_pd = df_tren.to_pandas()
        ma_col = f"ma_{window_ma}d"

        fig_tren = go.Figure()
        fig_tren.add_trace(
            go.Scatter(
                x=tren_pd["periode_waktu"],
                y=tren_pd["volume_artikel"],
                mode="lines+markers",
                name="Volume Artikel",
                line=dict(color="#93c5fd", width=1.5),
            )
        )
        fig_tren.add_trace(
            go.Scatter(
                x=tren_pd["periode_waktu"],
                y=tren_pd[ma_col],
                mode="lines",
                name=f"Tren {window_ma} Periode (MA)",
                line=dict(color="#1d4ed8", width=2.5),
            )
        )

        outliers = tren_pd[tren_pd["is_outlier"]]
        if not outliers.empty:
            fig_tren.add_trace(
                go.Scatter(
                    x=outliers["periode_waktu"],
                    y=outliers["volume_artikel"],
                    mode="markers",
                    name="Lonjakan Anomali (IQR)",
                    marker=dict(color="#dc2626", size=10, symbol="diamond"),
                )
            )

        fig_tren.update_layout(
            template="plotly_white",
            hovermode="x unified",
            xaxis=dict(rangeslider=dict(visible=True), title="Periode Publikasi"),
            yaxis=dict(title="Jumlah Artikel"),
        )
        st.plotly_chart(fig_tren, use_container_width=True)

        st.subheader("Pola Jam & Hari Publikasi Redaksi (Heatmap)")
        if not df_heatmap.is_empty():
            nama_hari = {
                0: "Minggu",
                1: "Senin",
                2: "Selasa",
                3: "Rabu",
                4: "Kamis",
                5: "Jumat",
                6: "Sabtu",
            }
            heat_pd = df_heatmap.to_pandas()
            heat_pd["hari"] = heat_pd["hari_ke"].map(nama_hari)
            pivot_heat = (
                heat_pd.pivot(index="hari", columns="jam", values="volume_artikel")
                .reindex(["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])
                .fillna(0)
            )
            fig_heat = px.imshow(
                pivot_heat,
                labels=dict(x="Jam Publikasi (00-23 WIB)", y="Hari", color="Volume Berita"),
                color_continuous_scale="Blues",
                aspect="auto",
            )
            fig_heat.update_layout(template="plotly_white")
            st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.warning("Tidak ada data yang cocok dengan kombinasi filter terpilih.")

with tab2:
    if total_artikel > 0:
        c_kiri, c_kanan = st.columns(2)

        with c_kiri:
            st.subheader("Produktivitas Top Portal Media")
            if not df_portal.is_empty():
                portal_pd = df_portal.to_pandas().sort_values("total_artikel", ascending=True)
                fig_bar = px.bar(
                    portal_pd,
                    x="total_artikel",
                    y="source",
                    orientation="h",
                    text="total_artikel",
                    color="rata_kata",
                    color_continuous_scale="Blues",
                    labels={
                        "total_artikel": "Jumlah Artikel",
                        "source": "Portal Media",
                        "rata_kata": "Rata-rata Kata",
                    },
                    template="plotly_white",
                )
                fig_bar.update_traces(texttemplate="%{text:,}", textposition="outside")
                st.plotly_chart(fig_bar, use_container_width=True)

        with c_kanan:
            st.subheader("Proporsi Rubrik / Kanal Berita")
            if not df_kanal.is_empty():
                fig_pie = px.pie(
                    df_kanal.to_pandas(),
                    names="kanal",
                    values="jumlah_artikel",
                    hole=0.4,
                    template="plotly_white",
                )
                fig_pie.update_traces(textposition="inside", textinfo="percent+label")
                st.plotly_chart(fig_pie, use_container_width=True)

        st.subheader("Sebaran Panjang Artikel (Kuartil Kata) per Portal")
        if not df_portal.is_empty():
            portal_q = df_portal.to_pandas()
            fig_box = go.Figure()
            fig_box.add_trace(
                go.Box(
                    x=portal_q["source"],
                    q1=portal_q["q1_kata"],
                    median=portal_q["median_kata"],
                    q3=portal_q["q3_kata"],
                    lowerfence=portal_q["q1_kata"],
                    upperfence=portal_q["max_kata"],
                    name="Distribusi Panjang Kata",
                    marker_color="#1d4ed8",
                )
            )
            fig_box.update_layout(
                template="plotly_white",
                xaxis_title="Portal Media",
                yaxis_title="Jumlah Kata per Artikel",
            )
            st.plotly_chart(fig_box, use_container_width=True)
    else:
        st.warning("Tidak ada data yang cocok dengan kombinasi filter terpilih.")

with tab3:
    st.subheader("Cuplikan Data Terstruktur (Maksimal 100 Baris Terfilter)")
    if not df_sampel.is_empty():
        sampel_pd = df_sampel.to_pandas()
        st.dataframe(sampel_pd, use_container_width=True, hide_index=True)

        st.download_button(
            label="⬇️ Unduh Cuplikan CSV",
            data=sampel_pd.to_csv(index=False).encode("utf-8"),
            file_name="cuplikan_berita_terfilter.csv",
            mime="text/csv",
        )
    else:
        st.warning("Tidak ada artikel yang ditemukan untuk filter saat ini.")

    st.divider()
    st.subheader("Evaluasi Analitik Lanjutan (Deteksi Lonjakan Berita)")
    metrik = muat_metrik_model()
    if metrik:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Precision", f"{metrik.get('precision', 0):.2f}")
        m2.metric("Recall", f"{metrik.get('recall', 0):.2f}")
        m3.metric("F1-Score", f"{metrik.get('f1_score', 0):.2f}")
        m4.metric("Ambang P95 Harian", f"{metrik.get('ambang_p95_harian', 0)} berita")
        st.caption(f"Model: {metrik.get('model', '-')}")