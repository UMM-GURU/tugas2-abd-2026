"""Modul inti UI bertema gelap editorial untuk TaxiPulse Analytics."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

import duckdb
import numpy as np
import plotly.graph_objects as go
import polars as pl
import pyconify
import requests
import streamlit as st
from sklearn.ensemble import HistGradientBoostingRegressor

from src import queries as q

DISTANCE_ORDER = [
    "Dekat (<2 mi)",
    "Sedang (2-5 mi)",
    "Jauh (5-15 mi)",
    "Sangat Jauh (>15 mi)",
]
DAY_ORDER = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BOROUGH_MODEL_MAP = {
    "Manhattan": 0,
    "Queens": 1,
    "Brooklyn": 2,
    "Bronx": 3,
}

# Palet editorial terkendali: warm taxi-brass + neutral slate
COLOR_ACCENT = "#c9a86a"
COLOR_PRIMARY = "#7388a8"
COLOR_MUTED = "#535d70"
COLOR_CORAL = "#b86b6b"
COLOR_SAGE = "#6d968e"
PALETTE_DISCRETE = [
    "#c9a86a",
    "#7388a8",
    "#6d968e",
    "#929bad",
    "#b86b6b",
    "#535d70",
]
COLOR_SCALE_SOFT = [
    [0.0, "#171b24"],
    [0.45, "#3e4e68"],
    [0.82, "#7388a8"],
    [1.0, "#c9a86a"],
]


def inject_soft_dark_css() -> None:
    """CSS editorial tanpa box-per-box, kontrol underline bersih, dan transisi halus."""
    st.markdown(
        """
        <style>
        @keyframes editorialFade {
            from {
                opacity: 0;
                transform: translateY(5px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        [data-testid="stMainBlockContainer"] {
            max-width: 100%;
            padding: 4.35rem 2.5rem 2.5rem 2.5rem;
            animation: editorialFade 240ms cubic-bezier(0.22, 1, 0.36, 1);
        }

        /* Header editorial dengan garis tipis tunggal */
        .tp-header {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 1rem;
            margin: 0 0 1.15rem 0;
            padding-bottom: 0.7rem;
            border-bottom: 1px solid #232733;
        }
        .tp-header-left {
            display: flex;
            align-items: center;
            gap: 0.6rem;
        }
        .tp-header-title {
            font-size: 1.38rem;
            font-weight: 600;
            color: #e5e7ec;
            letter-spacing: -0.02em;
        }
        .tp-header-meta {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            color: #7c8699;
        }

        .tp-section-title {
            display: flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.82rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #8b95a7;
            margin: 0.9rem 0 0.35rem 0;
        }

        .tp-hairline {
            border: none;
            border-top: 1px solid #232733;
            margin: 1rem 0 1.15rem 0;
        }

        /* Strip KPI tanpa kotak-per-kotak: hanya garis horizontal atas-bawah + pemisah tipis antar metrik */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
            border-top: 1px solid #262b38;
            border-bottom: 1px solid #262b38;
            padding: 0.65rem 0;
            margin-bottom: 1.1rem;
        }
        [data-testid="stMetric"] {
            background: transparent !important;
            border: none !important;
            padding: 0.25rem 0.75rem !important;
            min-height: 76px;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"]:not(:first-child) [data-testid="stMetric"] {
            border-left: 1px solid #232733 !important;
            padding-left: 1.25rem !important;
        }
        [data-testid="stMetricLabel"] p {
            font-size: 0.74rem !important;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #7c8699 !important;
        }
        [data-testid="stMetricValue"] {
            font-variant-numeric: tabular-nums;
            font-size: 1.85rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.025em;
            color: #e5e7ec !important;
        }
        .tp-sim-sub {
            font-size: 0.78rem;
            color: #8b95a7;
            margin-top: -0.35rem;
            padding-left: 0.75rem;
            font-variant-numeric: tabular-nums;
        }

        /* Kontrol segmented menjadi underline tabs minimalis (tanpa kotak) */
        [data-testid="stSegmentedControl"] > div {
            background: transparent !important;
            border: none !important;
            border-bottom: 1px solid #232733 !important;
            border-radius: 0 !important;
            gap: 0.85rem !important;
            padding: 0 !important;
        }
        [data-testid="stSegmentedControl"] button,
        [data-testid="stBaseButton-segmented_control"],
        [data-testid="stBaseButton-segmented_controlActive"] {
            background: transparent !important;
            border: none !important;
            border-bottom: 2px solid transparent !important;
            border-radius: 0 !important;
            padding: 0.35rem 0.15rem !important;
            color: #7c8699 !important;
            transition: color 160ms ease, border-color 180ms ease, transform 110ms ease !important;
        }
        [data-testid="stSegmentedControl"] button[aria-checked="true"],
        [data-testid="stBaseButton-segmented_controlActive"] {
            color: #e5e7ec !important;
            border-bottom: 2px solid #c9a86a !important;
        }
        [data-testid="stSegmentedControl"] button:hover,
        [data-testid="stBaseButton-segmented_control"]:hover {
            color: #cbd5e1 !important;
        }
        [data-testid="stSegmentedControl"] button:active,
        [data-testid="stBaseButton-segmented_control"]:active,
        [data-testid="stBaseButton-segmented_controlActive"]:active,
        .stButton > button:active {
            transform: scale(0.975) !important;
        }

        /* Tombol & link navbar dengan transisi halus tanpa glow */
        .stButton > button,
        [data-testid="stHeader"] a,
        [data-testid="stHeader"] button {
            transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease, transform 120ms ease !important;
        }
        .stButton > button {
            background: transparent !important;
            border: 1px solid #2a303f !important;
            border-radius: 4px !important;
            color: #cbd5e1 !important;
        }
        .stButton > button:hover {
            border-color: #c9a86a !important;
            color: #e5e7ec !important;
        }

        /* Input select/multiselect rata tanpa bubble berlebihan */
        [data-baseweb="select"] > div {
            background-color: #161921 !important;
            border-color: #262b38 !important;
            border-radius: 4px !important;
            transition: border-color 160ms ease !important;
        }
        [data-baseweb="select"] > div:hover {
            border-color: #465066 !important;
        }

        /* Strip status & notifikasi tunggal (tanpa box bertumpuk) */
        .tp-notice-strip {
            display: flex;
            align-items: flex-start;
            gap: 0.65rem;
            padding: 0.65rem 0 0.65rem 0.85rem;
            margin: 0.5rem 0 1rem 0;
            border-left: 2px solid #c9a86a;
            color: #cbd5e1;
            font-size: 0.9rem;
            line-height: 1.5;
            animation: editorialFade 200ms ease-out;
        }

        /* Daftar insight editorial bernomor 01..06 tanpa kotak-per-kotak */
        .tp-insight-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 1.15rem 2.25rem;
            padding: 0.6rem 0 0.9rem 0;
            border-top: 1px solid #232733;
            border-bottom: 1px solid #232733;
            margin-bottom: 1.15rem;
            animation: editorialFade 240ms ease-out;
        }
        @media (max-width: 900px) {
            .tp-insight-grid {
                grid-template-columns: 1fr;
            }
        }
        .tp-insight-item {
            display: flex;
            gap: 0.85rem;
            align-items: flex-start;
        }
        .tp-insight-num {
            font-size: 1.15rem;
            font-weight: 600;
            color: #c9a86a;
            font-variant-numeric: tabular-nums;
            line-height: 1.3;
            min-width: 1.7rem;
        }
        .tp-insight-body {
            font-size: 0.89rem;
            color: #cbd5e1;
            line-height: 1.52;
        }
        .tp-insight-body strong {
            color: #e5e7ec;
            font-weight: 600;
        }

        /* Garis pemisah tipis untuk kolom simulasi */
        .tp-sim-note {
            border-left: 2px solid #353d4f;
            padding: 0.35rem 0 0.35rem 0.9rem;
            margin-top: 0.5rem;
            font-size: 0.88rem;
            color: #a9b4c7;
            line-height: 1.55;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=86400, show_spinner=False)
def get_lucide_svg(name: str, color: str = "#8b95a7", size: int = 16) -> str:
    """Mengambil SVG vektor Lucide melalui pyconify dengan fallback aman jika luring."""
    try:
        raw = pyconify.svg("lucide", name, color=color, height=size, width=size)
        return raw.decode("utf-8")
    except (requests.RequestException, OSError, ValueError):
        return ""


def render_page_header(title: str, icon_name: str, subtitle: str = "") -> None:
    """Menampilkan header editorial sejajar dengan ikon Lucide."""
    svg = get_lucide_svg(icon_name, color=COLOR_ACCENT, size=18)
    meta_html = f'<span class="tp-header-meta">{subtitle}</span>' if subtitle else ""
    st.markdown(
        (
            '<div class="tp-header">'
            f'<div class="tp-header-left">{svg}<span class="tp-header-title">{title}</span></div>'
            f"{meta_html}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_section_heading(title: str, icon_name: str) -> None:
    """Menampilkan label bagian editorial yang ringkas."""
    svg = get_lucide_svg(icon_name, color=COLOR_ACCENT, size=14)
    st.markdown(
        f'<div class="tp-section-title">{svg}<span>{title}</span></div>',
        unsafe_allow_html=True,
    )


def render_notice_strip(messages: Sequence[str], icon_name: str = "sliders-horizontal") -> None:
    """Menggabungkan satu atau beberapa pemberitahuan ke dalam satu garis aksen tanpa box."""
    svg = get_lucide_svg(icon_name, color=COLOR_ACCENT, size=16)
    joined = "<br/>".join(messages)
    st.markdown(
        f'<div class="tp-notice-strip"><div>{svg}</div><div>{joined}</div></div>',
        unsafe_allow_html=True,
    )


def render_editorial_insights(insights: Sequence[tuple[str, str]]) -> None:
    """Merender insight bernomor 01..06 dalam grid tipografi tanpa kotak-per-kotak."""
    blocks = []
    for idx, (heading, body) in enumerate(insights, start=1):
        blocks.append(
            f'<div class="tp-insight-item">'
            f'<div class="tp-insight-num">{idx:02d}</div>'
            f'<div class="tp-insight-body"><strong>{heading}</strong> &mdash; {body}</div>'
            f"</div>"
        )
    st.markdown(f'<div class="tp-insight-grid">{"".join(blocks)}</div>', unsafe_allow_html=True)


@st.cache_resource(ttl=3600, show_spinner="Menyiapkan data...")
def init_duckdb_warehouse(base_uri: str = q.DEFAULT_HF_BASE_URI) -> duckdb.DuckDBPyConnection:
    """Membuat koneksi DuckDB dan menyalin tabel agregasi ringan (< 0.5 MB) ke memori."""
    con = q.get_duckdb_connection()
    for table_name in q.TABLE_FILES:
        from_expr = q.resolve_source(table_name, base_uri=base_uri)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table_name} AS SELECT * FROM {from_expr}")
    return con


@st.cache_resource(ttl=3600, show_spinner=False)
def init_simulation_models(_con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Melatih model surrogate ringan dari sampel model_predictions untuk simulasi."""
    df = q.query_model_predictions(_con.cursor(), limit=5000)
    if df.is_empty():
        return {"fare_model": None, "dur_model": None, "max_dist": 25.0}

    X = np.column_stack(
        [
            df["trip_distance"].to_numpy(),
            df["jam"].to_numpy(),
            [BOROUGH_MODEL_MAP.get(w, 4) for w in df["wilayah"].to_list()],
        ]
    )
    fare_model = HistGradientBoostingRegressor(max_iter=60, max_depth=5, random_state=42)
    fare_model.fit(X, df["predicted_fare"].to_numpy())

    dur_model = HistGradientBoostingRegressor(max_iter=60, max_depth=5, random_state=42)
    dur_model.fit(X, df["predicted_duration"].to_numpy())
    return {
        "fare_model": fare_model,
        "dur_model": dur_model,
        "max_dist": float(df["trip_distance"].max()),
    }


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_filter_options(_con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Mengambil opsi filter unik dan rentang tanggal dari tabel agregasi harian."""
    return q.get_filter_options(_con.cursor())


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_kpi_summary(
    _con: duckdb.DuckDBPyConnection,
    start_date: date | None,
    end_date: date | None,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> dict[str, float | int]:
    """Mengambil ringkasan metrik KPI terfilter."""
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
    start_date: date | None,
    end_date: date | None,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil perbandingan antar-borough dan metode bayar."""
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
    start_date: date | None,
    end_date: date | None,
    wilayah: tuple[str, ...],
    payment_labels: tuple[str, ...],
    kategori_jarak: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil kuantil tarif per wilayah dan kategori jarak."""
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
    """Mengambil Top-N rute zona jemput -> antar."""
    return q.query_top_routes(_con.cursor(), wilayah=wilayah, limit=limit)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_anomaly_summary(
    _con: duckdb.DuckDBPyConnection,
    bulan: tuple[str, ...],
    wilayah: tuple[str, ...],
) -> pl.DataFrame:
    """Mengambil ringkasan anomali IQR per wilayah dan bulan."""
    return q.query_anomaly_summary(_con.cursor(), bulan=bulan, wilayah=wilayah)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_anomaly_samples(
    _con: duckdb.DuckDBPyConnection,
    wilayah: tuple[str, ...],
    kategori_anomali: tuple[str, ...] | None = None,
    limit: int = 2000,
) -> pl.DataFrame:
    """Mengambil sampel berstrata hasil IsolationForest."""
    return q.query_anomaly_samples(
        _con.cursor(),
        wilayah=wilayah,
        kategori_anomali=kategori_anomali,
        limit=limit,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_model_metrics(
    _con: duckdb.DuckDBPyConnection,
    target: str | None = None,
) -> pl.DataFrame:
    """Mengambil tabel evaluasi metrik model regresi."""
    return q.query_model_metrics(_con.cursor(), target=target)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_feature_importance(
    _con: duckdb.DuckDBPyConnection,
    target: str,
) -> pl.DataFrame:
    """Mengambil permutation feature importance."""
    return q.query_feature_importance(_con.cursor(), target=target)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_model_predictions(
    _con: duckdb.DuckDBPyConnection,
    wilayah: tuple[str, ...],
    limit: int = 1500,
) -> pl.DataFrame:
    """Mengambil sampel prediksi vs aktual pada data uji Maret 2024."""
    return q.query_model_predictions(_con.cursor(), wilayah=wilayah, limit=limit)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_data_quality(_con: duckdb.DuckDBPyConnection) -> pl.DataFrame:
    """Mengambil statistik audit pembersihan data pipeline."""
    return q.query_data_quality(_con.cursor())


def normalize_date_range(raw_range: Any, min_date: date, max_date: date) -> tuple[date, date]:
    """Menjaga rentang tanggal tetap valid termasuk saat baru tanggal awal dipilih."""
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
    """Memetakan rentang tanggal menjadi kode bulan (YYYY-MM) yang tersedia."""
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


def order_distance_categories(categories: Sequence[str]) -> list[str]:
    """Mengurutkan label kategori jarak secara logis."""
    ordered = [item for item in DISTANCE_ORDER if item in categories]
    for item in categories:
        if item not in ordered:
            ordered.append(item)
    return ordered


def map_distance_to_category(distance_miles: float) -> str:
    """Memetakan jarak angka (mil) ke kategori jarak standar dataset."""
    if distance_miles < 2.0:
        return "Dekat (<2 mi)"
    if distance_miles < 5.0:
        return "Sedang (2-5 mi)"
    if distance_miles < 15.0:
        return "Jauh (5-15 mi)"
    return "Sangat Jauh (>15 mi)"


def apply_editorial_chart(
    fig: go.Figure,
    title: str,
    xaxis_title: str,
    yaxis_title: str,
    height: int = 390,
    horizontal_labels: bool = False,
) -> go.Figure:
    """Menerapkan grafik transparan menyatu kanvas tanpa kotak latar tambahan."""
    left_margin = 10 if horizontal_labels else 48
    fig.update_layout(
        title={"text": title, "x": 0.0, "xanchor": "left", "font": {"size": 14, "color": "#e5e7ec"}},
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#949eae", "size": 11},
        xaxis_title=xaxis_title,
        yaxis_title=yaxis_title,
        height=height,
        margin={"l": left_margin, "r": 12, "t": 54, "b": 42},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.01, "xanchor": "right", "x": 1.0},
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="#262b38",
        tickfont={"color": "#8b95a7"},
        title_font={"color": "#8b95a7"},
        automargin=True,
    )
    fig.update_yaxes(
        showgrid=not horizontal_labels,
        gridcolor="rgba(255,255,255,0.055)",
        zeroline=False,
        tickfont={"color": "#8b95a7"},
        title_font={"color": "#8b95a7"},
        automargin=True,
    )
    return fig


def _reset_global_filters(
    min_date: date,
    max_date: date,
    wilayah_options: list[str],
    payment_options: list[str],
    jarak_options: list[str],
) -> None:
    """Callback untuk mengembalikan seluruh filter global ke nilai awal."""
    st.session_state["flt_dates"] = (min_date, max_date)
    st.session_state["flt_wilayah"] = list(wilayah_options)
    st.session_state["flt_payment"] = list(payment_options)
    st.session_state["flt_jarak"] = list(jarak_options)


def render_sidebar_global_filters(options: dict[str, Any]) -> dict[str, Any]:
    """Menyediakan filter global ringkas di sidebar (default tertutup)."""
    min_date: date = options["min_date"]
    max_date: date = options["max_date"]
    wilayah_options: list[str] = options["wilayah"]
    payment_options: list[str] = options["payment_label"]
    jarak_options = order_distance_categories(options["kategori_jarak"])

    st.session_state.setdefault("flt_dates", (min_date, max_date))
    st.session_state.setdefault("flt_wilayah", list(wilayah_options))
    st.session_state.setdefault("flt_payment", list(payment_options))
    st.session_state.setdefault("flt_jarak", list(jarak_options))

    st.sidebar.subheader("Filter Global")
    st.sidebar.button(
        "Reset Filter",
        width="stretch",
        on_click=_reset_global_filters,
        args=(min_date, max_date, wilayah_options, payment_options, jarak_options),
    )

    raw_range = st.sidebar.date_input(
        "Rentang Tanggal",
        min_value=min_date,
        max_value=max_date,
        key="flt_dates",
    )
    start_date, end_date = normalize_date_range(raw_range, min_date, max_date)

    selected_wilayah = st.sidebar.multiselect("Wilayah Jemput", options=wilayah_options, key="flt_wilayah")
    selected_payments = st.sidebar.multiselect("Metode Pembayaran", options=payment_options, key="flt_payment")
    selected_distances = st.sidebar.multiselect("Kategori Jarak", options=jarak_options, key="flt_jarak")

    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "bulan": derive_selected_months(start_date, end_date, options["bulan"]),
        "wilayah": tuple(selected_wilayah),
        "payment_labels": tuple(selected_payments),
        "kategori_jarak": tuple(selected_distances),
    }
    st.session_state["active_filters"] = filters
    return filters


def get_active_context() -> tuple[duckdb.DuckDBPyConnection, dict[str, Any], dict[str, Any]]:
    """Mengambil koneksi DuckDB, opsi filter, dan filter aktif untuk halaman saat ini."""
    if "db_con" not in st.session_state:
        st.session_state["db_con"] = init_duckdb_warehouse()
    if "filter_options" not in st.session_state:
        st.session_state["filter_options"] = fetch_filter_options(st.session_state["db_con"])
    con = st.session_state["db_con"]
    options = st.session_state["filter_options"]
    if "active_filters" not in st.session_state:
        min_date: date = options["min_date"]
        max_date: date = options["max_date"]
        st.session_state["active_filters"] = {
            "start_date": min_date,
            "end_date": max_date,
            "bulan": tuple(options["bulan"]),
            "wilayah": tuple(options["wilayah"]),
            "payment_labels": tuple(options["payment_label"]),
            "kategori_jarak": tuple(order_distance_categories(options["kategori_jarak"])),
        }
    return con, options, st.session_state["active_filters"]


def has_valid_selections(filters: dict[str, Any]) -> bool:
    """Memastikan seluruh filter multiselect memiliki minimal satu pilihan."""
    return bool(filters["wilayah"] and filters["payment_labels"] and filters["kategori_jarak"])


def render_empty_state(messages: Sequence[str] | None = None) -> None:
    """Menampilkan satu strip pemberitahuan tanpa kotak saat hasil filter kosong."""
    items = list(messages) if messages else [
        "Kombinasi filter saat ini menghasilkan 0 perjalanan; buka sidebar kiri atau ubah pilihan di halaman ini."
    ]
    render_notice_strip(items, icon_name="sliders-horizontal")


def build_dynamic_insights(
    con: duckdb.DuckDBPyConnection,
    filters: dict[str, Any],
    kpi: dict[str, float | int],
    has_data: bool,
) -> list[tuple[str, str]]:
    """Menyusun minimal 5 pasangan (judul, narasi angka nyata) dari kueri DuckDB."""
    insights: list[tuple[str, str]] = []
    if has_data:
        df_daily = fetch_daily_trends(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
        df_hourly = (
            fetch_hourly_heatmap(
                con,
                bulan=filters["bulan"],
                wilayah=filters["wilayah"],
                payment_labels=filters["payment_labels"],
            )
            if filters["bulan"]
            else pl.DataFrame()
        )
        if not df_daily.is_empty():
            peak_day = df_daily.sort("trip_count", descending=True).row(0, named=True)
            low_day = df_daily.sort("trip_count").row(0, named=True)
            hourly_note = ""
            if not df_hourly.is_empty():
                hourly_by_hour = (
                    df_hourly.group_by("jam")
                    .agg(
                        [
                            pl.col("trip_count").sum().alias("trips"),
                            (pl.col("avg_speed") * pl.col("trip_count")).sum().alias("weighted_spd"),
                        ]
                    )
                    .with_columns((pl.col("weighted_spd") / pl.col("trips")).alias("mean_speed"))
                )
                peak_hr = hourly_by_hour.sort("trips", descending=True).row(0, named=True)
                slow_hr = hourly_by_hour.sort("mean_speed").row(0, named=True)
                hourly_note = (
                    f" Puncak per jam terjadi pukul {int(peak_hr['jam']):02d}:00 "
                    f"({int(peak_hr['trips']):,} trip), terlambat pukul "
                    f"{int(slow_hr['jam']):02d}:00 ({float(slow_hr['mean_speed']):.2f} mph)."
                )
            insights.append(
                (
                    "Pola Temporal &amp; Jam Sibuk",
                    (
                        f"Dari <b>{int(kpi['total_trips']):,}</b> perjalanan, puncak harian terjadi pada "
                        f"<b>{peak_day['tanggal']}</b> (<b>{int(peak_day['trip_count']):,}</b> trip) dan "
                        f"terendah pada <b>{low_day['tanggal']}</b> (<b>{int(low_day['trip_count']):,}</b> trip).{hourly_note}"
                    ),
                )
            )

        df_comp = fetch_borough_comparison(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
        if not df_comp.is_empty():
            by_borough = (
                df_comp.group_by("wilayah")
                .agg(pl.col("trip_count").sum().alias("trips"))
                .sort("trips", descending=True)
            )
            top_b = by_borough.row(0, named=True)
            top_share = float(top_b["trips"]) * 100.0 / max(float(kpi["total_trips"]), 1.0)
            by_pay = {
                row["payment_label"]: row
                for row in df_comp.group_by("payment_label")
                .agg(
                    [
                        pl.col("trip_count").sum().alias("trips"),
                        (pl.col("avg_tip_pct") * pl.col("trip_count")).sum().alias("w_tip"),
                    ]
                )
                .to_dicts()
            }
            pay_note = ""
            if "Kartu Kredit" in by_pay and "Tunai" in by_pay:
                cc = by_pay["Kartu Kredit"]
                cash = by_pay["Tunai"]
                cc_tip = float(cc["w_tip"]) / max(float(cc["trips"]), 1.0)
                cash_tip = float(cash["w_tip"]) / max(float(cash["trips"]), 1.0)
                pay_note = f" Tip Kartu Kredit rata-rata <b>{cc_tip:.2f}%</b>, sedangkan Tunai tercatat <b>{cash_tip:.2f}%</b>."
            insights.append(
                (
                    "Dominasi Wilayah &amp; Pembayaran",
                    (
                        f"<b>{top_b['wilayah']}</b> menyumbang <b>{int(top_b['trips']):,}</b> perjalanan "
                        f"(<b>{top_share:.1f}%</b> dari total terfilter).{pay_note}"
                    ),
                )
            )

        df_dist = fetch_distance_fare_distribution(
            con,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
            kategori_jarak=filters["kategori_jarak"],
        )
        df_routes = fetch_top_routes(con, wilayah=filters["wilayah"], limit=1)
        if not df_dist.is_empty():
            near_rows = df_dist.filter(pl.col("kategori_jarak") == "Dekat (<2 mi)")
            far_rows = df_dist.filter(pl.col("kategori_jarak") == "Sangat Jauh (>15 mi)")
            parts: list[str] = []
            if not near_rows.is_empty():
                parts.append(f"median jarak dekat (&lt;2 mi) <b>${float(near_rows['p50_fare'].median()):.2f}</b>")
            if not far_rows.is_empty():
                parts.append(f"persentil-95 jarak &gt;15 mi menyentuh <b>${float(far_rows['p95_fare'].max()):.2f}</b>")
            route_note = ""
            if not df_routes.is_empty():
                top_r = df_routes.row(0, named=True)
                route_note = (
                    f" Rute tersibuk: <b>{top_r['rute']}</b> "
                    f"(<b>{int(top_r['trip_count']):,}</b> trip, rata-rata <b>${float(top_r['avg_fare']):.2f}</b>)."
                )
            dist_text = " dan ".join(parts) if parts else "tarif naik tajam seiring kategori jarak"
            insights.append(("Kuantil Tarif &amp; Rute Utama", f"{dist_text.capitalize()}.{route_note}"))

        df_anom = (
            fetch_anomaly_summary(con, bulan=filters["bulan"], wilayah=filters["wilayah"])
            if filters["bulan"]
            else pl.DataFrame()
        )
        if not df_anom.is_empty():
            top_rate = df_anom.sort("anomaly_rate_pct", descending=True).row(0, named=True)
            top_abs = df_anom.sort("total_anomali", descending=True).row(0, named=True)
            insights.append(
                (
                    "Sebaran Anomali IQR",
                    (
                        f"Persentase tertinggi di <b>{top_rate['wilayah']}</b> (<b>{float(top_rate['anomaly_rate_pct']):.2f}%</b> "
                        f"dari <b>{int(top_rate['total_trips']):,}</b> trip); volume terbanyak di <b>{top_abs['wilayah']}</b> "
                        f"(<b>{int(top_abs['total_anomali']):,}</b> kasus: <b>{int(top_abs['anom_tarif_tinggi']):,}</b> tarif/mil tinggi, "
                        f"<b>{int(top_abs['anom_macet_ekstrem']):,}</b> macet ekstrem)."
                    ),
                )
            )

    df_metrics = fetch_model_metrics(con)
    df_fi_fare = fetch_feature_importance(con, target="Tarif (USD)")
    df_fi_dur = fetch_feature_importance(con, target="Durasi (Menit)")
    if not df_metrics.is_empty():
        fare_hgb = df_metrics.filter(
            (pl.col("target") == "Tarif (USD)") & (pl.col("model") == "HistGradientBoostingRegressor")
        )
        fare_ridge = df_metrics.filter(
            (pl.col("target") == "Tarif (USD)") & (pl.col("model") == "Ridge Regression (Baseline)")
        )
        dur_hgb = df_metrics.filter(
            (pl.col("target") == "Durasi (Menit)") & (pl.col("model") == "HistGradientBoostingRegressor")
        )
        model_parts: list[str] = []
        if not fare_hgb.is_empty() and not fare_ridge.is_empty():
            h = fare_hgb.row(0, named=True)
            r = fare_ridge.row(0, named=True)
            drop = (float(r["rmse"]) - float(h["rmse"])) * 100.0 / max(float(r["rmse"]), 1e-6)
            model_parts.append(
                f"Tarif: HistGradientBoosting RMSE <b>${float(h['rmse']):.3f}</b> (R2 <b>{float(h['r2']):.4f}</b>), "
                f"turun <b>{drop:.1f}%</b> dari Ridge (<b>${float(r['rmse']):.3f}</b>)"
            )
        if not dur_hgb.is_empty():
            d = dur_hgb.row(0, named=True)
            model_parts.append(
                f"Durasi: RMSE <b>{float(d['rmse']):.3f} mnt</b> (R2 <b>{float(d['r2']):.4f}</b>)"
            )
        fi_note = ""
        if df_fi_fare.height >= 2 and df_fi_dur.height >= 2:
            f1, f2 = df_fi_fare.row(0, named=True), df_fi_fare.row(1, named=True)
            d2 = df_fi_dur.row(1, named=True)
            fi_note = (
                f" Penentu utama: <b>{f1['fitur']}</b> (<b>{float(f1['importance_mean']):.4f}</b>), "
                f"disusul <b>{f2['fitur']}</b> (tarif) dan <b>{d2['fitur']}</b> (durasi)."
            )
        insights.append(("Evaluasi Model Maret 2024", f"{'; '.join(model_parts)}.{fi_note}"))

    df_quality = fetch_data_quality(con)
    if df_quality.height >= 2:
        raw_row = df_quality.row(0, named=True)
        clean_row = df_quality.row(-1, named=True)
        insights.append(
            (
                "Audit Kualitas Pipeline",
                (
                    f"Penyaringan out-of-core meringkas <b>{int(raw_row['jumlah_baris']):,}</b> baris mentah "
                    f"menjadi <b>{int(clean_row['jumlah_baris']):,}</b> baris bersih "
                    f"(<b>{float(clean_row['persentase_tersisa']):.1f}%</b>) dalam 9 tabel ringan."
                ),
            )
        )

    return insights
