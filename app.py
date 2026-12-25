"""Aplikasi utama dashboard interaktif TaxiPulse Analytics (NYC Yellow Taxi Q1 2024)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

import duckdb
import streamlit as st

from src import queries as q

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
    selected_distances = st.sidebar.multiselect(
        "Kategori Jarak:",
        options=jarak_options,
        default=jarak_options,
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
        st.subheader("Tren Perjalanan Harian dan Kepadatan Jam Sibuk")
        if not has_data:
            render_empty_filter_notice()
        else:
            bulan_aktif = ", ".join(filters["bulan"]) if filters["bulan"] else "-"
            st.info(
                f"Kerangka filter aktif siap untuk grafik tren harian & heatmap jam sibuk "
                f"(periode {filters['start_date']} s.d. {filters['end_date']}, bulan: {bulan_aktif}). "
                "Visualisasi Plotly dan narasi insight akan ditambahkan pada tahap berikutnya."
            )

    with tab_wilayah:
        st.subheader("Perbandingan Borough, Distribusi Tarif, dan Top Rute")
        if not has_data:
            render_empty_filter_notice()
        else:
            st.info(
                f"Kerangka filter aktif siap untuk visualisasi komparasi {len(filters['wilayah'])} "
                "wilayah, kuantil tarif per kategori jarak, dan top rute zona."
            )

    with tab_ml:
        st.subheader("Deteksi Anomali Perjalanan dan Evaluasi Model Prediksi")
        if not has_data:
            render_empty_filter_notice()
        else:
            st.info(
                "Kerangka filter aktif siap untuk grafik anomali IQR, sampel IsolationForest, "
                "metrik evaluasi model regresi, feature importance, dan prediksi vs aktual."
            )

    with tab_kualitas:
        st.subheader("Audit Kualitas Data dan Cuplikan Ringkasan")
        if not has_data:
            render_empty_filter_notice()
        else:
            st.info(
                "Bagian ini akan menampilkan grafik funnel pembersihan data (>9 juta baris Q1 2024) "
                "serta tabel ringkasan terfilter."
            )


if __name__ == "__main__":
    main()
