
import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import streamlit as st

from src.anomaly_model import evaluate_anomaly_model
from src.queries import (
    deteksi_anomali_iqr_polars,
    hitung_moving_average_polars,
    query_distribusi,
    query_grid,
    query_kpi,
    query_ringkasan_tahunan,
    query_top_grid,
)

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================

st.set_page_config(
    page_title="NUSA DATA | Population Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 NUSA DATA")
st.markdown(
    "**Indonesia Population Analytics Dashboard**  \n"
    "Analisis estimasi populasi Indonesia berbasis data WorldPop."
)

st.caption(
    "Sumber: WorldPop — Indonesia 100m Population | "
    "Periode: 2010, 2015, 2020"
)


# ==========================================
# FUNGSI CACHE DATA
# ==========================================

@st.cache_data
def load_summary():
    return query_ringkasan_tahunan()


@st.cache_data
def load_kpi(year):
    return query_kpi(year)


@st.cache_data
def load_grid(year):
    return query_grid(year)


@st.cache_data
def load_distribution(year):
    return query_distribusi(year)


@st.cache_data
def load_anomalies(year):
    grid = query_grid(year)
    return deteksi_anomali_iqr_polars(grid)


@st.cache_data
def load_ml_evaluation(year):
    grid = query_grid(year)
    return evaluate_anomaly_model(grid)


# ==========================================
# SIDEBAR FILTER
# ==========================================

st.sidebar.title("🔍 Filter Analisis")

selected_year = st.sidebar.selectbox(
    "Pilih Tahun",
    options=[2010, 2015, 2020],
    index=2
)

top_n = st.sidebar.slider(
    "Jumlah Grid Teratas",
    min_value=5,
    max_value=50,
    value=10,
    step=5
)

st.sidebar.divider()

st.sidebar.info(
    "Dashboard menggunakan agregasi grid geografis "
    "dengan ukuran sekitar 0,25 derajat."
)


# ==========================================
# LOAD DATA
# ==========================================

summary = load_summary()
kpi_df = load_kpi(selected_year)
grid = load_grid(selected_year)
distribution = load_distribution(selected_year)
anomalies = load_anomalies(selected_year)
ml_evaluation = load_ml_evaluation(selected_year)

kpi = kpi_df.row(0, named=True)
# Filter rentang estimasi populasi per grid
population_min = float(grid["population_sum"].min())
population_max = float(grid["population_sum"].max())
population_range = st.sidebar.slider(
    "Rentang Estimasi Populasi per Grid",
    min_value=population_min,
    max_value=population_max,
    value=(population_min, population_max),
    help="Filter grafik grid, peta, tabel, dan unduhan.",
)
filtered_grid = grid.filter(pl.col("population_sum").is_between(population_range[0], population_range[1], closed="both"))
st.sidebar.caption(f"Grid setelah filter: {filtered_grid.height:,} dari {grid.height:,}")


# ==========================================
# KPI CARDS
# ==========================================

st.subheader(f"Ringkasan Populasi Tahun {selected_year}")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Estimasi Populasi",
    f"{kpi['total_populasi']:,.0f}"
)

col2.metric(
    "Jumlah Grid",
    f"{kpi['jumlah_grid']:,}"
)

col3.metric(
    "Rata-rata Populasi per Grid",
    f"{kpi['rata_rata_populasi_grid']:,.2f}"
)

col4.metric(
    "Grid dengan Estimasi Tertinggi",
    f"{kpi['populasi_grid_tertinggi']:,.0f}"
)

st.divider()


# ==========================================
# TAB DASHBOARD
# ==========================================

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Tren Temporal",
    "📊 Distribusi & Outlier",
    "🗺️ Peta Persebaran",
    "📋 Data & Unduhan",
    "💡 Insight Utama"
])


# ==========================================
# TAB 1: TREN TEMPORAL
# ==========================================

with tab1:
    st.subheader("Tren Estimasi Populasi Indonesia")

    moving = hitung_moving_average_polars(
        summary,
        window_size=2
    )

    trend_pd = moving.to_pandas()

    fig_trend = go.Figure()

    fig_trend.add_trace(
        go.Scatter(
            x=trend_pd["year"],
            y=trend_pd["total_populasi"],
            mode="lines+markers",
            name="Total Estimasi Populasi",
            line={"width": 3}
        )
    )

    fig_trend.add_trace(
        go.Scatter(
            x=trend_pd["year"],
            y=trend_pd["moving_average"],
            mode="lines+markers",
            name="Moving Average 2 Periode",
            line={"width": 2, "dash": "dash"}
        )
    )

    fig_trend.update_layout(
        template="plotly_white",
        xaxis_title="Tahun",
        yaxis_title="Estimasi Populasi",
        hovermode="x unified",
        xaxis={
            "tickmode": "array",
            "tickvals": [2010, 2015, 2020],
            "rangeslider": {"visible": True}
        },
        legend={"orientation": "h", "y": 1.12}
    )

    st.plotly_chart(
        fig_trend,
        use_container_width=True
    )

    st.markdown("**Ringkasan Tahunan**")
    st.dataframe(
        summary.to_pandas(),
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "Moving average menggunakan jendela 2 periode. "
        "Karena hanya tersedia tiga tahun pengamatan, "
        "hasilnya bersifat eksploratif."
    )


# ==========================================
# TAB 2: DISTRIBUSI DAN OUTLIER
# ==========================================

with tab2:
    st.subheader(
        f"Distribusi Estimasi Populasi Grid — {selected_year}"
    )

    col1, col2 = st.columns(2)

    with col1:
        fig_distribution = px.bar(
            distribution.to_pandas(),
            x="kategori",
            y="jumlah_grid",
            text="jumlah_grid",
            title="Jumlah Grid per Kategori",
            labels={
                "kategori": "Kategori Estimasi Populasi",
                "jumlah_grid": "Jumlah Grid"
            },
            template="plotly_white"
        )

        st.plotly_chart(
            fig_distribution,
            use_container_width=True
        )

    with col2:
        fig_box = px.box(
            filtered_grid.to_pandas(),
            y="population_sum",
            title="Sebaran Estimasi Populasi per Grid",
            labels={
                "population_sum": "Estimasi Populasi"
            },
            template="plotly_white"
        )

        st.plotly_chart(
            fig_box,
            use_container_width=True
        )

    st.divider()

    st.subheader("Analisis Distribusi dan Hubungan Antarvariabel")

    if filtered_grid.is_empty():
        st.warning("Tidak ada grid pada rentang populasi yang dipilih.")
    else:
        chart_data = filtered_grid.to_pandas()
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            fig_histogram = px.histogram(
                chart_data,
                x="population_sum",
                nbins=30,
                title="Histogram Estimasi Populasi per Grid",
                labels={
                    "population_sum": "Estimasi Populasi",
                    "count": "Frekuensi Grid"
                },
                template="plotly_white"
            )
            st.plotly_chart(
                fig_histogram,
                use_container_width=True
            )

        with chart_col2:
            fig_scatter = px.scatter(
                chart_data,
                x="pixel_count",
                y="population_sum",
                color="population_mean",
                title="Hubungan Jumlah Piksel dan Estimasi Populasi",
                labels={
                    "pixel_count": "Jumlah Piksel",
                    "population_sum": "Estimasi Populasi",
                    "population_mean": "Rata-rata Populasi per Piksel"
                },
                template="plotly_white"
            )
            st.plotly_chart(
                fig_scatter,
                use_container_width=True
            )

    st.divider()

    st.subheader("Deteksi Outlier dengan Metode IQR")

    col1, col2 = st.columns(2)

    col1.metric(
        "Jumlah Grid Outlier",
        f"{anomalies.height:,}"
    )

    col2.metric(
        "Persentase Grid Outlier",
        f"{(anomalies.height / grid.height * 100):.2f}%"
        if grid.height > 0 else "0%"
    )

    st.caption(
        "Outlier merupakan nilai ekstrem secara statistik "
        "berdasarkan batas IQR, bukan otomatis kesalahan data."
    )

    st.dataframe(
        anomalies.head(20).to_pandas(),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
    st.divider()
    st.subheader("Evaluasi Machine Learning — Isolation Forest")

    st.caption(
        f"Evaluasi menggunakan data tahun {selected_year} "
        "dengan anomali sintetis pada data pengujian."
    )

    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("Precision", f"{ml_evaluation['precision']:.3f}")
    metric2.metric("Recall", f"{ml_evaluation['recall']:.3f}")
    metric3.metric("F1-Score", f"{ml_evaluation['f1']:.3f}")
    metric4.metric("ROC-AUC", f"{ml_evaluation['roc_auc']:.3f}")

    st.write("**Ringkasan evaluasi model**")
    st.write(f"- Data latih: {ml_evaluation['train_rows']:,} baris")
    st.write(
        f"- Data uji normal: {ml_evaluation['clean_test_rows']:,} baris"
    )
    st.write(
        f"- Anomali sintetis: "
        f"{ml_evaluation['synthetic_anomaly_rows']:,} baris"
    )
    st.write(
        f"- Faktor simulasi lonjakan populasi: "
        f"{ml_evaluation['anomaly_multiplier']:.0f} kali"
    )

    matrix = ml_evaluation["confusion_matrix"]
    st.write("**Confusion Matrix**")
    st.dataframe(
        pl.DataFrame({
            "Kelas Aktual": ["Normal", "Anomali"],
            "Prediksi Normal": [matrix[0][0], matrix[1][0]],
            "Prediksi Anomali": [matrix[0][1], matrix[1][1]],
        }),
        use_container_width=True,
        hide_index=True,
    )

    st.warning(
        "Evaluasi menggunakan label anomali sintetis, bukan bukti "
        "anomali nyata pada wilayah tertentu. Validasi operasional "
        "memerlukan label anomali aktual."
    )


# TAB 3: PETA PERSEBARAN
# ==========================================

with tab3:
    st.subheader(
        f"Peta Persebaran Estimasi Populasi — {selected_year}"
    )

    map_df = filtered_grid.to_pandas()

    fig_map = px.scatter_geo(
        map_df,
        lat="latitude",
        lon="longitude",
        size="population_sum",
        color="population_sum",
        hover_data={
            "latitude": ":.4f",
            "longitude": ":.4f",
            "population_sum": ":,.2f",
            "population_mean": ":,.2f",
            "pixel_count": True
        },
        size_max=15,
        projection="natural earth",
        title="Persebaran Estimasi Populasi per Grid",
        labels={
            "population_sum": "Estimasi Populasi",
            "population_mean": "Rata-rata per Piksel"
        },
        color_continuous_scale="Viridis"
    )

    fig_map.update_geos(
        scope="asia",
        showcountries=True,
        showland=True,
        landcolor="rgb(243, 243, 243)",
        fitbounds="locations"
    )

    fig_map.update_layout(
        height=650,
        margin={"l": 0, "r": 0, "t": 50, "b": 0}
    )

    st.plotly_chart(
        fig_map,
        use_container_width=True
    )

    st.info(
        "Peta menampilkan titik pusat grid agregasi sekitar "
        "0,25 derajat. Ini bukan peta batas administrasi "
        "provinsi atau kabupaten."
    )


# ==========================================
# TAB 4: DATA DAN UNDUHAN
# ==========================================

with tab4:
    st.subheader(
        f"Data Populasi Terstruktur — {selected_year}"
    )

    st.write(
        f"Total data setelah filter: **{filtered_grid.height:,} dari {grid.height:,} grid**"
    )

    st.dataframe(
        filtered_grid.head(100).to_pandas(),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="⬇️ Download Data CSV",
        data=filtered_grid.write_csv(),
        file_name=f"nusa_data_population_{selected_year}.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader(f"Top {top_n} Grid dengan Estimasi Tertinggi")

    top_grid = query_top_grid(
        selected_year,
        top_n
    )

    st.dataframe(
        top_grid.to_pandas(),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
with tab5:
    st.subheader("Lima Insight Utama Populasi Indonesia")
    st.caption("Temuan berdasarkan analisis data WorldPop periode 2010–2020.")

    st.markdown("### 1. Estimasi populasi Indonesia terus meningkat")
    st.write("Total estimasi populasi meningkat dari sekitar 239,87 juta pada 2010 menjadi 262,57 juta pada 2020, atau tumbuh sekitar 9,46% selama sepuluh tahun.")

    st.markdown("### 2. Laju pertumbuhan populasi melambat")
    st.write("Pertumbuhan estimasi populasi pada periode 2010–2015 sekitar 5,01%, kemudian melambat menjadi sekitar 4,24% pada periode 2015–2020.")

    st.markdown("### 3. Terdapat konsentrasi populasi yang tinggi pada satu grid")
    st.write("Pada 2020, grid dengan estimasi populasi tertinggi mencapai sekitar 13,69 juta pada koordinat 106,855828 BT dan 6,217378 LS. Nilainya lebih dari dua kali grid tertinggi berikutnya yang sekitar 6,39 juta.")

    st.markdown("### 4. Sebagian besar grid memiliki estimasi populasi minimal 100")
    st.write("Dari 3.664 grid pada 2020, sebanyak 3.450 grid atau 94,16% memiliki estimasi populasi minimal 100. Sebanyak 214 grid berada di bawah nilai tersebut.")

    st.markdown("### 5. IQR mengidentifikasi sejumlah grid dengan nilai ekstrem")
    st.write("Metode Interquartile Range (IQR) mengidentifikasi 477 grid atau sekitar 13,02% sebagai outlier pada 2020. Nilai ekstrem ini perlu ditinjau lebih lanjut dan tidak otomatis berarti kesalahan data.")

    st.divider()
    st.info("Catatan interpretasi: Data WorldPop merupakan estimasi berbasis grid, bukan hasil pencacahan sensus resmi. Hasil analisis dipengaruhi resolusi spasial dan proses agregasi data.")

# FOOTER
# ==========================================

st.divider()

st.caption(
    "NUSA DATA — Indonesia Population Analytics Dashboard | "
    "Tugas 2 Analisis Big Data 2026"
)
