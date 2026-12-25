"""Aplikasi utama dashboard interaktif TaxiPulse Analytics (NYC Yellow Taxi Q1 2024)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

import duckdb
import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import streamlit as st

from src import queries as q

DISTANCE_ORDER = [
    "Dekat (<2 mi)",
    "Sedang (2-5 mi)",
    "Jauh (5-15 mi)",
    "Sangat Jauh (>15 mi)",
]
DAY_ORDER = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

st.set_page_config(
    page_title="TaxiPulse Analytics — NYC Yellow Taxi Q1 2024",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(ttl=3600, show_spinner="Memuat ringkasan data dari HuggingFace Datasets...")
def init_duckdb_warehouse(base_uri: str = q.DEFAULT_HF_BASE_URI) -> duckdb.DuckDBPyConnection:
    """Membuat koneksi DuckDB dan menyalin tabel agregasi ringan (< 0.5 MB) ke memori."""
    con = q.get_duckdb_connection()
    # Salin tabel agregasi ringan sekali saja agar interaksi filter tidak mengunduh ulang dari HF
    for table_name in q.TABLE_FILES:
        from_expr = q.resolve_source(table_name, base_uri=base_uri)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table_name} AS SELECT * FROM {from_expr}")
    return con


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_filter_options(_con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Mengambil daftar opsi filter unik dan rentang tanggal dari tabel agregasi harian."""
    return q.get_filter_options(_con.cursor())


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_kpi_summary(
    _con: duckdb.DuckDBPyConnection,
    start_date: date,
    end_date: date,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> dict[str, float | int]:
    """Mengambil ringkasan metrik KPI terfilter menggunakan kueri berparameter DuckDB."""
    df = q.query_kpi_summary(
        _con.cursor(),
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )
    if df.is_empty():
        return {
            "total_trips": 0,
            "avg_fare": 0.0,
            "avg_distance": 0.0,
            "avg_duration": 0.0,
            "avg_tip_pct": 0.0,
            "total_revenue": 0.0,
        }
    return df.row(0, named=True)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_daily_trends(
    _con: duckdb.DuckDBPyConnection,
    start_date: date,
    end_date: date,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil tren harian beserta moving average 7 hari terfilter."""
    return q.query_daily_trends(
        _con.cursor(),
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
        ma_window=7,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_hourly_heatmap(
    _con: duckdb.DuckDBPyConnection,
    bulan: tuple[str, ...],
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil agregasi pola perjalanan per hari dan jam."""
    return q.query_hourly_heatmap(
        _con.cursor(),
        bulan=bulan,
        wilayah=wilayah,
        payment_labels=payment_labels,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_borough_comparison(
    _con: duckdb.DuckDBPyConnection,
    start_date: date,
    end_date: date,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil perbandingan volume, tarif, dan rasio tip antar-borough dan metode bayar."""
    return q.query_borough_comparison(
        _con.cursor(),
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_distance_fare_distribution(
    _con: duckdb.DuckDBPyConnection,
    start_date: date,
    end_date: date,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil ringkasan kuantil tarif per wilayah dan kategori jarak."""
    return q.query_distance_fare_distribution(
        _con.cursor(),
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_top_routes(
    _con: duckdb.DuckDBPyConnection,
    wilayah: tuple[str, ...],
    limit: int,
) -> pl.DataFrame:
    """Mengambil Top-N rute zona jemput -> antar berdasarkan jumlah perjalanan."""
    return q.query_top_routes(_con.cursor(), wilayah=wilayah, limit=limit)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_data_quality(_con: duckdb.DuckDBPyConnection) -> pl.DataFrame:
    """Mengambil statistik audit pembersihan data per tahap pipeline."""
    return q.query_data_quality(_con.cursor())


def normalize_date_range(
    raw_range: Any,
    min_date: date,
    max_date: date,
) -> tuple[date, date]:
    """Menjaga rentang tanggal tetap valid termasuk saat pengguna baru memilih tanggal awal."""
    if isinstance(raw_range, (tuple, list)):
        if len(raw_range) == 2:
            start_dt, end_dt = raw_range[0], raw_range[1]
            return (start_dt, end_dt) if start_dt <= end_dt else (end_dt, start_dt)
        if len(raw_range) == 1:
            return raw_range[0], raw_range[0]
    if isinstance(raw_range, date):
        return raw_range, raw_range
    return min_date, max_date


def derive_selected_months(
    start_date: date,
    end_date: date,
    available_months: Sequence[str],
) -> tuple[str, ...]:
    """Memetakan rentang tanggal terpilih menjadi daftar kode bulan (YYYY-MM) yang tersedia."""
    available_set = set(available_months)
    months: list[str] = []
    year, month = start_date.year, start_date.month
    while (year, month) <= (end_date.year, end_date.month):
        code = f"{year:04d}-{month:02d}"
        if code in available_set:
            months.append(code)
        month += 1
        if month > 12:
            month = 1
            year += 1
    return tuple(months)


def apply_standard_layout(
    fig: go.Figure,
    title: str,
    xaxis_title: str,
    yaxis_title: str,
    height: int = 420,
) -> go.Figure:
    """Menerapkan styling Plotly yang seragam pada seluruh grafik dashboard."""
    fig.update_layout(
        title={"text": title, "x": 0.0, "xanchor": "left"},
        template="plotly_white",
        xaxis_title=xaxis_title,
        yaxis_title=yaxis_title,
        height=height,
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
    )
    return fig


def render_sidebar_filters(options: dict[str, Any]) -> dict[str, Any]:
    """Menampilkan widget filter di sidebar dan mengembalikan pilihan pengguna."""
    st.sidebar.header("Filter Analisis")

    min_date: date = options["min_date"]
    max_date: date = options["max_date"]
    raw_range = st.sidebar.date_input(
        "Rentang Tanggal:",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    start_date, end_date = normalize_date_range(raw_range, min_date, max_date)

    wilayah_options: list[str] = options["wilayah"]
    selected_wilayah = st.sidebar.multiselect(
        "Wilayah Jemput (Borough):",
        options=wilayah_options,
        default=wilayah_options,
    )

    payment_options: list[str] = options["payment_label"]
    selected_payments = st.sidebar.multiselect(
        "Metode Pembayaran:",
        options=payment_options,
        default=payment_options,
    )

    jarak_options: list[str] = options["kategori_jarak"]
    ordered_jarak = [item for item in DISTANCE_ORDER if item in jarak_options]
    for item in jarak_options:
        if item not in ordered_jarak:
            ordered_jarak.append(item)

    selected_distances = st.sidebar.multiselect(
        "Kategori Jarak:",
        options=ordered_jarak,
        default=ordered_jarak,
    )

    st.sidebar.divider()
    st.sidebar.caption(
        "Cakupan filter: seluruh filter aktif pada KPI dan analisis harian/wilayah. "
        "Heatmap jam sibuk dan ringkasan anomali difilter pada tingkat bulan dan wilayah."
    )

    return {
        "start_date": start_date,
        "end_date": end_date,
        "bulan": derive_selected_months(start_date, end_date, options["bulan"]),
        "wilayah": tuple(selected_wilayah),
        "payment_labels": tuple(selected_payments),
        "kategori_jarak": tuple(selected_distances),
    }


def render_kpi_cards(kpi: dict[str, float | int], active_boroughs: int) -> None:
    """Menampilkan 4 kartu KPI utama dan ringkasan metrik pendukung."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Perjalanan", f"{int(kpi['total_trips']):,}")
    col2.metric("Rata-rata Tarif", f"${float(kpi['avg_fare']):,.2f}")
    col3.metric("Rata-rata Jarak", f"{float(kpi['avg_distance']):,.2f} mi")
    col4.metric("Rata-rata Tip", f"{float(kpi['avg_tip_pct']):,.2f}%")

    st.caption(
        f"Durasi rata-rata: {float(kpi['avg_duration']):,.2f} menit | "
        f"Total nilai transaksi: ${float(kpi['total_revenue']):,.2f} | "
        f"Wilayah aktif: {active_boroughs}"
    )


def render_empty_filter_notice() -> None:
    """Menampilkan pesan informatif saat kombinasi filter menghasilkan data kosong."""
    st.warning(
        "Tidak ada data yang cocok dengan kombinasi filter terpilih. "
        "Pastikan setiap filter di sidebar memiliki minimal satu pilihan aktif."
    )


def render_temporal_tab(con: duckdb.DuckDBPyConnection, filters: dict[str, Any]) -> None:
    """Merender Tab 1: grafik tren harian (+ MA 7 hari) dan heatmap hari vs jam."""
    st.subheader("Tren Perjalanan Harian dan Rata-rata Bergerak 7 Hari")
    df_daily = fetch_daily_trends(
        con,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
        kategori_jarak=filters["kategori_jarak"],
    )
    if df_daily.is_empty():
        render_empty_filter_notice()
        return

    trend_metric = st.radio(
        "Pilih Metrik Tren Harian:",
        options=["Volume Perjalanan", "Rata-rata Tarif (USD)"],
        horizontal=True,
    )

    df_daily_pd = df_daily.to_pandas()
    if trend_metric == "Volume Perjalanan":
        daily_col, ma_col = "trip_count", "ma_7d_trips"
        y_label = "Jumlah Perjalanan"
        chart_title = "Tren Volume Perjalanan Harian dan Moving Average 7 Hari"
    else:
        daily_col, ma_col = "avg_fare", "ma_7d_fare"
        y_label = "Rata-rata Tarif (USD)"
        chart_title = "Tren Rata-rata Tarif Harian dan Moving Average 7 Hari"

    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Scatter(
            x=df_daily_pd["tanggal"],
            y=df_daily_pd[daily_col],
            mode="lines",
            name="Nilai Harian",
            line={"color": "#93c5fd", "width": 1.5},
        )
    )
    fig_trend.add_trace(
        go.Scatter(
            x=df_daily_pd["tanggal"],
            y=df_daily_pd[ma_col],
            mode="lines",
            name="Moving Average 7 Hari",
            line={"color": "#1d4ed8", "width": 2.5},
        )
    )
    apply_standard_layout(fig_trend, chart_title, "Tanggal Keberangkatan", y_label)
    fig_trend.update_layout(hovermode="x unified", xaxis={"rangeslider": {"visible": True}})
    st.plotly_chart(fig_trend, width="stretch")

    st.subheader("Pola Kepadatan dan Kecepatan per Hari dan Jam")
    if not filters["bulan"]:
        render_empty_filter_notice()
        return

    df_hourly = fetch_hourly_heatmap(
        con,
        bulan=filters["bulan"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
    )
    if df_hourly.is_empty():
        render_empty_filter_notice()
        return

    heatmap_metric = st.radio(
        "Pilih Metrik Heatmap:",
        options=["Total Perjalanan", "Kecepatan Rata-rata (mph)"],
        horizontal=True,
    )
    if heatmap_metric == "Total Perjalanan":
        value_col, colorscale, cb_title = "trip_count", "Blues", "Total Trip"
        hm_title = "Heatmap Kepadatan Perjalanan per Hari dan Jam"
    else:
        value_col, colorscale, cb_title = "avg_speed", "YlOrRd_r", "Kecepatan (mph)"
        hm_title = "Heatmap Kecepatan Rata-rata Lalu Lintas per Hari dan Jam"

    df_hourly_pd = df_hourly.to_pandas()
    pivot_df = (
        df_hourly_pd.pivot(index="hari_nama", columns="jam", values=value_col)
        .reindex(index=DAY_ORDER, columns=list(range(24)))
    )
    fig_heatmap = go.Figure(
        data=go.Heatmap(
            z=pivot_df.values,
            x=[f"{hour:02d}:00" for hour in pivot_df.columns],
            y=pivot_df.index.tolist(),
            colorscale=colorscale,
            colorbar={"title": cb_title},
            hoverongaps=False,
        )
    )
    apply_standard_layout(
        fig_heatmap,
        hm_title,
        "Jam Keberangkatan (WIB/Lokal NYC)",
        "Hari dalam Minggu",
        height=390,
    )
    fig_heatmap.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_heatmap, width="stretch")
    st.caption(
        "Cakupan heatmap: diagregasi per bulan terpilih "
        f"({', '.join(filters['bulan'])}), wilayah, dan metode pembayaran."
    )


def render_geography_tab(con: duckdb.DuckDBPyConnection, filters: dict[str, Any]) -> None:
    """Merender Tab 2: perbandingan borough, kuantil tarif kategori jarak, dan top rute."""
    st.subheader("Perbandingan Wilayah Jemput dan Metode Pembayaran")
    df_comp = fetch_borough_comparison(
        con,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
        kategori_jarak=filters["kategori_jarak"],
    )
    if df_comp.is_empty():
        render_empty_filter_notice()
        return

    comp_metric_label = st.radio(
        "Pilih Metrik Perbandingan Borough:",
        options=["Volume Perjalanan", "Rata-rata Tip (%)", "Rata-rata Tarif (USD)"],
        horizontal=True,
    )
    metric_map = {
        "Volume Perjalanan": ("trip_count", "Jumlah Perjalanan"),
        "Rata-rata Tip (%)": ("avg_tip_pct", "Persentase Tip (%)"),
        "Rata-rata Tarif (USD)": ("avg_fare", "Rata-rata Tarif (USD)"),
    }
    comp_col, comp_y_label = metric_map[comp_metric_label]

    fig_comp = px.bar(
        df_comp.to_pandas(),
        x="wilayah",
        y=comp_col,
        color="payment_label",
        barmode="group",
        labels={"wilayah": "Wilayah Jemput", "payment_label": "Metode Pembayaran", comp_col: comp_y_label},
    )
    apply_standard_layout(
        fig_comp,
        f"Perbandingan {comp_metric_label} antar-Borough dan Metode Pembayaran",
        "Wilayah Jemput (Borough)",
        comp_y_label,
    )
    st.plotly_chart(fig_comp, width="stretch")

    st.subheader("Distribusi Kuantil Tarif per Kategori Jarak")
    df_dist = fetch_distance_fare_distribution(
        con,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
        kategori_jarak=filters["kategori_jarak"],
    )
    if df_dist.is_empty():
        render_empty_filter_notice()
    else:
        available_dist_boroughs = sorted(df_dist["wilayah"].unique().to_list())
        default_idx = available_dist_boroughs.index("Manhattan") if "Manhattan" in available_dist_boroughs else 0
        focus_borough = st.selectbox(
            "Pilih Wilayah untuk Detail Kuantil Tarif (Median vs Rata-rata vs P95):",
            options=available_dist_boroughs,
            index=default_idx,
        )
        df_dist_focus = df_dist.filter(pl.col("wilayah") == focus_borough).to_pandas()
        # Urutkan kategori jarak secara logis, bukan alfabetis
        order_index = {name: idx for idx, name in enumerate(DISTANCE_ORDER)}
        df_dist_focus["sort_key"] = df_dist_focus["kategori_jarak"].map(lambda val: order_index.get(val, 99))
        df_dist_focus = df_dist_focus.sort_values("sort_key")

        fig_dist = go.Figure()
        for col_name, label, color in [
            ("p50_fare", "Median Tarif (P50)", "#60a5fa"),
            ("avg_fare", "Rata-rata Tarif", "#1d4ed8"),
            ("p95_fare", "Persentil 95 (P95)", "#1e3a8a"),
        ]:
            fig_dist.add_trace(
                go.Bar(
                    x=df_dist_focus["kategori_jarak"],
                    y=df_dist_focus[col_name],
                    name=label,
                    marker_color=color,
                )
            )
        fig_dist.update_layout(barmode="group")
        apply_standard_layout(
            fig_dist,
            f"Perbandingan Kuantil Tarif di {focus_borough} menurut Kategori Jarak",
            "Kategori Jarak Perjalanan",
            "Tarif (USD)",
        )
        st.plotly_chart(fig_dist, width="stretch")

        min_f = float(df_dist_focus["min_fare"].min())
        max_f = float(df_dist_focus["max_fare"].max())
        st.caption(
            f"Rentang tarif minimum–maksimum teramati di {focus_borough}: "
            f"${min_f:,.2f} s.d. ${max_f:,.2f}."
        )

    st.subheader("Top Rute Zona Jemput ke Zona Tujuan")
    top_n = st.slider("Jumlah Rute Teratas (Top-N):", min_value=5, max_value=25, value=10, step=1)
    df_routes = fetch_top_routes(con, wilayah=filters["wilayah"], limit=top_n)
    if df_routes.is_empty():
        render_empty_filter_notice()
    else:
        fig_routes = px.bar(
            df_routes.to_pandas(),
            x="trip_count",
            y="rute",
            orientation="h",
            color="avg_fare",
            color_continuous_scale="Blues",
            hover_data=["pu_borough", "do_borough", "avg_distance", "avg_duration", "total_revenue"],
            labels={
                "trip_count": "Jumlah Perjalanan",
                "rute": "Rute Zona (Jemput -> Tujuan)",
                "avg_fare": "Rata-rata Tarif ($)",
            },
        )
        apply_standard_layout(
            fig_routes,
            f"Top {top_n} Rute Zona Terpadat (Q1 2024)",
            "Jumlah Perjalanan",
            "Rute Zona",
            height=max(380, top_n * 28),
        )
        fig_routes.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_routes, width="stretch")
        st.caption(
            "Catatan cakupan: Top rute diagregasi secara global pada Q1 2024 dan difilter "
            "berdasarkan borough asal penjemputan (pu_borough)."
        )


def render_quality_tab(con: duckdb.DuckDBPyConnection, filters: dict[str, Any]) -> None:
    """Merender Tab 4: audit penyaringan data pipeline dan tabel cuplikan terfilter."""
    st.subheader("Audit Penyaringan Data Skala Besar (Pipeline Out-of-Core)")
    df_quality = fetch_data_quality(con)
    if df_quality.is_empty():
        st.info("Statistik kualitas data belum tersedia.")
    else:
        df_q_pd = df_quality.to_pandas()
        df_q_pd["label_teks"] = df_q_pd.apply(
            lambda row: f"{int(row['jumlah_baris']):,} ({row['persentase_tersisa']:.1f}%)",
            axis=1,
        )
        fig_funnel = px.funnel(
            df_q_pd,
            x="jumlah_baris",
            y="tahap",
            text="label_teks",
            labels={"jumlah_baris": "Jumlah Baris", "tahap": "Tahap Pembersihan"},
        )
        fig_funnel.update_traces(marker={"color": "#1d4ed8"}, textposition="inside")
        apply_standard_layout(
            fig_funnel,
            "Corong Audit Kualitas Data NYC Yellow Taxi (Q1 2024)",
            "Jumlah Baris",
            "Tahap Penyaringan",
            height=380,
        )
        st.plotly_chart(fig_funnel, width="stretch")
        st.caption("Statistik audit dihitung dari seluruh dataset mentah Q1 2024 pada pipeline offline.")

    st.subheader("Cuplikan Tabel Data Terstruktur")
    table_choice = st.radio(
        "Pilih Ringkasan Tabel:",
        options=["Tren Harian Terfilter", "Perbandingan Borough Terfilter", "Top 25 Rute Zona"],
        horizontal=True,
    )
    if table_choice == "Tren Harian Terfilter":
        df_view = fetch_daily_trends(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
    elif table_choice == "Perbandingan Borough Terfilter":
        df_view = fetch_borough_comparison(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
    else:
        df_view = fetch_top_routes(con, wilayah=filters["wilayah"], limit=25)

    if df_view.is_empty():
        render_empty_filter_notice()
    else:
        st.dataframe(df_view.to_pandas(), width="stretch", hide_index=True)


def main() -> None:
    st.title("TaxiPulse Analytics: Mobilitas NYC Yellow Taxi (Q1 2024)")
    st.markdown(
        "Dashboard analitik interaktif untuk tren perjalanan, distribusi tarif antar-wilayah, "
        "deteksi anomali, dan evaluasi model prediksi tarif/durasi dari dataset publik "
        "HuggingFace (`IniGipp/tugas2bigdata`)."
    )

    try:
        con = init_duckdb_warehouse()
        options = fetch_filter_options(con)
    except (duckdb.Error, OSError, RuntimeError, ValueError) as exc:
        st.error(
            "Gagal terhubung ke dataset HuggingFace Datasets. "
            f"Periksa koneksi jaringan atau status dataset publik (`{q.DEFAULT_HF_BASE_URI}`). "
            f"Detail: {exc}"
        )
        st.stop()

    if options["min_date"] is None or options["max_date"] is None:
        st.error("Tabel agregasi harian tidak memiliki rentang tanggal yang valid.")
        st.stop()

    filters = render_sidebar_filters(options)

    # Cegah src/queries.py menganggap list filter kosong sebagai "semua nilai"
    selections_complete = bool(
        filters["wilayah"] and filters["payment_labels"] and filters["kategori_jarak"]
    )

    if selections_complete:
        kpi = fetch_kpi_summary(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
    else:
        kpi = {
            "total_trips": 0,
            "avg_fare": 0.0,
            "avg_distance": 0.0,
            "avg_duration": 0.0,
            "avg_tip_pct": 0.0,
            "total_revenue": 0.0,
        }

    has_data = selections_complete and int(kpi["total_trips"]) > 0
    render_kpi_cards(kpi, active_boroughs=len(filters["wilayah"]))

    tab_tren, tab_wilayah, tab_ml, tab_kualitas = st.tabs(
        [
            "Tren Temporal & Volume",
            "Analisis Wilayah & Rute",
            "Deteksi Anomali & Model ML",
            "Kualitas Data & Cuplikan",
        ]
    )

    with tab_tren:
        if not has_data:
            render_empty_filter_notice()
        else:
            render_temporal_tab(con, filters)

    with tab_wilayah:
        if not has_data:
            render_empty_filter_notice()
        else:
            render_geography_tab(con, filters)

    with tab_ml:
        st.subheader("Deteksi Anomali Perjalanan dan Evaluasi Model Prediksi")
        if not has_data:
            render_empty_filter_notice()
        else:
            st.info(
                "Visualisasi deteksi anomali IQR, sampel IsolationForest, evaluasi model regresi "
                "(Ridge vs HistGradientBoostingRegressor), serta narasi insight akan dilengkapi pada Tahap 3."
            )

    with tab_kualitas:
        if not has_data:
            render_empty_filter_notice()
        else:
            render_quality_tab(con, filters)


if __name__ == "__main__":
    main()
