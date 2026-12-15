
import streamlit as st
import polars as pl
import plotly.express as px
import plotly.graph_objects as go

from src.queries import (
    query_ringkasan_tahunan,
    query_kpi,
    query_grid,
    query_top_grid,
    query_distribusi,
    hitung_moving_average_polars,
    deteksi_anomali_iqr_polars,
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

kpi = kpi_df.row(0, named=True)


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

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Tren Temporal",
    "📊 Distribusi & Outlier",
    "🗺️ Peta Persebaran",
    "📋 Data & Unduhan"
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
            line=dict(width=3)
        )
    )

    fig_trend.add_trace(
        go.Scatter(
            x=trend_pd["year"],
            y=trend_pd["moving_average"],
            mode="lines+markers",
            name="Moving Average 2 Periode",
            line=dict(width=2, dash="dash")
        )
    )

    fig_trend.update_layout(
        template="plotly_white",
        xaxis_title="Tahun",
        yaxis_title="Estimasi Populasi",
        hovermode="x unified",
        xaxis=dict(
            tickmode="array",
            tickvals=[2010, 2015, 2020],
            rangeslider=dict(visible=True)
        ),
        legend=dict(orientation="h", y=1.12)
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
            grid.to_pandas(),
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
# TAB 3: PETA PERSEBARAN
# ==========================================

with tab3:
    st.subheader(
        f"Peta Persebaran Estimasi Populasi — {selected_year}"
    )

    map_df = grid.to_pandas()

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
        margin=dict(l=0, r=0, t=50, b=0)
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
        f"Total data: **{grid.height:,} grid**"
    )

    st.dataframe(
        grid.head(100).to_pandas(),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="⬇️ Download Data CSV",
        data=grid.write_csv(),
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
# FOOTER
# ==========================================

st.divider()

st.caption(
    "NUSA DATA — Indonesia Population Analytics Dashboard | "
    "Tugas 2 Analisis Big Data 2026"
)
