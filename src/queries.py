"""Modul kueri DuckDB berparameter (?) dan transformasi Polars untuk dashboard NYC Yellow Taxi.

Mendukung pembacaan langsung dari HuggingFace Datasets (`hf://datasets/...`) maupun tabel lokal/uji
sehingga dashboard Streamlit tetap ringan (< 1 GB RAM) dan unit test CI berjalan tanpa unduh data.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Any, Sequence

import duckdb
import polars as pl

DEFAULT_HF_BASE_URI = os.getenv(
    "HF_DATASET_BASE_URI",
    "hf://datasets/IniGipp/tugas2bigdata",
)

TABLE_FILES: dict[str, str] = {
    "trips_daily_agg": "trips_daily_agg.parquet",
    "trips_hourly_agg": "trips_hourly_agg.parquet",
    "trips_route_top": "trips_route_top.parquet",
    "anomaly_summary": "anomaly_summary.parquet",
    "anomaly_samples": "anomaly_samples.parquet",
    "model_metrics": "model_metrics.parquet",
    "model_feature_importance": "model_feature_importance.parquet",
    "model_predictions": "model_predictions.parquet",
    "data_quality_stats": "data_quality_stats.parquet",
}


def get_duckdb_connection(database: str = ":memory:") -> duckdb.DuckDBPyConnection:
    """Membuat koneksi DuckDB dengan ekstensi httpfs aktif untuk membaca URI hf://."""
    con = duckdb.connect(database=database)
    try:
        con.execute("INSTALL httpfs; LOAD httpfs;")
    except duckdb.Error:
        pass
    return con


def resolve_source(table_or_uri: str, base_uri: str | None = None) -> str:
    """Mengubah nama tabel logis menjadi ekspresi FROM DuckDB (tabel langsung atau read_parquet)."""
    if table_or_uri.startswith(("hf://", "http://", "https://")) or table_or_uri.endswith(".parquet"):
        escaped = table_or_uri.replace("'", "''")
        return f"read_parquet('{escaped}')"

    if base_uri:
        filename = TABLE_FILES.get(table_or_uri, f"{table_or_uri}.parquet")
        base_clean = base_uri.rstrip("/")
        if base_clean.startswith(("hf://", "http://", "https://")):
            full_uri = f"{base_clean}/{filename}"
        else:
            full_uri = (Path(base_clean) / filename).as_posix()
        escaped = full_uri.replace("'", "''")
        return f"read_parquet('{escaped}')"

    return table_or_uri


def _execute_to_polars(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    params: Sequence[Any] | None = None,
) -> pl.DataFrame:
    """Menjalankan kueri SQL berparameter di DuckDB dan mengembalikan Polars DataFrame."""
    bound_params = list(params) if params is not None else []
    try:
        rel = con.sql(sql, params=bound_params) if bound_params else con.sql(sql)
        return rel.pl()
    except (AttributeError, TypeError):
        cur = con.execute(sql, bound_params)
        if hasattr(cur, "to_arrow_table"):
            return pl.from_arrow(cur.to_arrow_table())
        return pl.from_arrow(cur.fetch_arrow_table())


def _append_in_clause(
    clauses: list[str],
    params: list[Any],
    column: str,
    values: Sequence[str] | None,
) -> None:
    """Menambahkan klausa filter IN (?, ...) secara aman jika daftar nilai tidak kosong."""
    if not values:
        return
    placeholders = ", ".join("?" for _ in values)
    clauses.append(f"{column} IN ({placeholders})")
    params.extend(values)


def _to_date(val: Any) -> date | None:
    """Menormalisasi nilai tanggal/timestamp dari DuckDB menjadi datetime.date."""
    if val is None:
        return None
    return val.date() if hasattr(val, "date") else val


def _clamp_limit(limit: int, max_limit: int = 10_000) -> int:
    """Membatasi parameter LIMIT pada rentang yang aman."""
    return max(1, min(int(limit), max_limit))


def _build_where_from_filters(
    filters: Sequence[tuple[str, Sequence[str] | None]],
) -> tuple[str, list[Any]]:
    """Membangun klausa WHERE berparameter dari pasangan (kolom, daftar_nilai)."""
    clauses: list[str] = []
    params: list[Any] = []
    for column, values in filters:
        _append_in_clause(clauses, params, column, values)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


def _build_daily_where(
    start_date: date | str | None = None,
    end_date: date | str | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
    kategori_jarak: Sequence[str] | None = None,
) -> tuple[str, list[Any]]:
    """Membangun klausa WHERE berparameter untuk tabel trips_daily_agg."""
    clauses: list[str] = []
    params: list[Any] = []

    if start_date is not None:
        clauses.append("tanggal >= CAST(? AS DATE)")
        params.append(str(start_date))
    if end_date is not None:
        clauses.append("tanggal <= CAST(? AS DATE)")
        params.append(str(end_date))

    _append_in_clause(clauses, params, "wilayah", wilayah)
    _append_in_clause(clauses, params, "payment_label", payment_labels)
    _append_in_clause(clauses, params, "kategori_jarak", kategori_jarak)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


def get_filter_options(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_daily_agg",
    base_uri: str | None = None,
) -> dict[str, Any]:
    """Mengambil opsi filter unik dan batas tanggal dari tabel agregasi harian."""
    from_expr = resolve_source(source, base_uri)
    bounds = _execute_to_polars(
        con,
        f"SELECT MIN(tanggal) AS min_date, MAX(tanggal) AS max_date FROM {from_expr}",
    )
    wilayah = _execute_to_polars(
        con,
        f"SELECT DISTINCT wilayah FROM {from_expr} ORDER BY wilayah",
    )["wilayah"].to_list()
    payments = _execute_to_polars(
        con,
        f"SELECT DISTINCT payment_label FROM {from_expr} ORDER BY payment_label",
    )["payment_label"].to_list()
    jarak = _execute_to_polars(
        con,
        f"SELECT DISTINCT kategori_jarak FROM {from_expr} ORDER BY kategori_jarak",
    )["kategori_jarak"].to_list()
    bulan = _execute_to_polars(
        con,
        f"SELECT DISTINCT bulan FROM {from_expr} ORDER BY bulan",
    )["bulan"].to_list()

    return {
        "min_date": _to_date(bounds["min_date"][0]) if bounds.height > 0 else None,
        "max_date": _to_date(bounds["max_date"][0]) if bounds.height > 0 else None,
        "wilayah": wilayah,
        "payment_label": payments,
        "kategori_jarak": jarak,
        "bulan": bulan,
    }


def query_kpi_summary(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_daily_agg",
    base_uri: str | None = None,
    start_date: date | str | None = None,
    end_date: date | str | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
    kategori_jarak: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Menghitung ringkasan metrik KPI terfilter dari trips_daily_agg."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_daily_where(
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )
    sql = f"""
        SELECT
            COALESCE(SUM(trip_count), 0) AS total_trips,
            COALESCE(ROUND(SUM(sum_fare) / NULLIF(SUM(trip_count), 0), 2), 0.0) AS avg_fare,
            COALESCE(ROUND(SUM(sum_distance) / NULLIF(SUM(trip_count), 0), 2), 0.0) AS avg_distance,
            COALESCE(ROUND(SUM(sum_duration) / NULLIF(SUM(trip_count), 0), 2), 0.0) AS avg_duration,
            COALESCE(ROUND(SUM(sum_tip) * 100.0 / NULLIF(SUM(sum_fare), 0), 2), 0.0) AS avg_tip_pct,
            COALESCE(ROUND(SUM(sum_total), 2), 0.0) AS total_revenue
        FROM {from_expr}
        {where_sql}
    """
    return _execute_to_polars(con, sql, params)


def query_daily_trends(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_daily_agg",
    base_uri: str | None = None,
    start_date: date | str | None = None,
    end_date: date | str | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
    kategori_jarak: Sequence[str] | None = None,
    ma_window: int = 7,
) -> pl.DataFrame:
    """Mengambil tren harian beserta moving average 7 hari menggunakan Polars."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_daily_where(
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )
    sql = f"""
        SELECT
            tanggal,
            SUM(trip_count) AS trip_count,
            ROUND(SUM(sum_fare) / NULLIF(SUM(trip_count), 0), 2) AS avg_fare,
            ROUND(SUM(sum_distance) / NULLIF(SUM(trip_count), 0), 2) AS avg_distance,
            ROUND(SUM(sum_tip) * 100.0 / NULLIF(SUM(sum_fare), 0), 2) AS avg_tip_pct
        FROM {from_expr}
        {where_sql}
        GROUP BY tanggal
        ORDER BY tanggal ASC
    """
    df = _execute_to_polars(con, sql, params)
    if df.is_empty():
        return df
    return df.with_columns(
        [
            pl.col("trip_count").rolling_mean(window_size=ma_window).round(1).alias(f"ma_{ma_window}d_trips"),
            pl.col("avg_fare").rolling_mean(window_size=ma_window).round(2).alias(f"ma_{ma_window}d_fare"),
        ]
    )


def query_hourly_heatmap(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_hourly_agg",
    base_uri: str | None = None,
    bulan: Sequence[str] | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Mengambil pola kepadatan perjalanan dan kecepatan rata-rata per hari x jam."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_where_from_filters(
        [("bulan", bulan), ("wilayah", wilayah), ("payment_label", payment_labels)]
    )

    sql = f"""
        SELECT
            hari_idx,
            hari_nama,
            jam,
            SUM(trip_count) AS trip_count,
            ROUND(SUM(sum_speed) / NULLIF(SUM(trip_count), 0), 2) AS avg_speed,
            ROUND(SUM(sum_fare) / NULLIF(SUM(trip_count), 0), 2) AS avg_fare
        FROM {from_expr}
        {where_sql}
        GROUP BY hari_idx, hari_nama, jam
        ORDER BY hari_idx ASC, jam ASC
    """
    return _execute_to_polars(con, sql, params)


def query_borough_comparison(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_daily_agg",
    base_uri: str | None = None,
    start_date: date | str | None = None,
    end_date: date | str | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
    kategori_jarak: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Membandingkan volume, tarif rata-rata, dan rasio tip antar borough & metode pembayaran."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_daily_where(
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )
    sql = f"""
        SELECT
            wilayah,
            payment_label,
            SUM(trip_count) AS trip_count,
            ROUND(SUM(sum_fare) / NULLIF(SUM(trip_count), 0), 2) AS avg_fare,
            ROUND(SUM(sum_distance) / NULLIF(SUM(trip_count), 0), 2) AS avg_distance,
            ROUND(SUM(sum_tip) * 100.0 / NULLIF(SUM(sum_fare), 0), 2) AS avg_tip_pct,
            ROUND(SUM(sum_speed) / NULLIF(SUM(trip_count), 0), 2) AS avg_speed
        FROM {from_expr}
        {where_sql}
        GROUP BY wilayah, payment_label
        ORDER BY trip_count DESC
    """
    return _execute_to_polars(con, sql, params)


def query_distance_fare_distribution(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_daily_agg",
    base_uri: str | None = None,
    start_date: date | str | None = None,
    end_date: date | str | None = None,
    wilayah: Sequence[str] | None = None,
    payment_labels: Sequence[str] | None = None,
    kategori_jarak: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Mengambil ringkasan distribusi tarif (min, median, p95, max) per wilayah & kategori jarak."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_daily_where(
        start_date=start_date,
        end_date=end_date,
        wilayah=wilayah,
        payment_labels=payment_labels,
        kategori_jarak=kategori_jarak,
    )
    sql = f"""
        SELECT
            wilayah,
            kategori_jarak,
            SUM(trip_count) AS trip_count,
            MIN(min_fare) AS min_fare,
            ROUND(MEDIAN(p50_fare), 2) AS p50_fare,
            ROUND(MEDIAN(p95_fare), 2) AS p95_fare,
            MAX(max_fare) AS max_fare,
            ROUND(SUM(sum_fare) / NULLIF(SUM(trip_count), 0), 2) AS avg_fare
        FROM {from_expr}
        {where_sql}
        GROUP BY wilayah, kategori_jarak
        ORDER BY wilayah ASC, avg_fare ASC
    """
    return _execute_to_polars(con, sql, params)


def query_top_routes(
    con: duckdb.DuckDBPyConnection,
    source: str = "trips_route_top",
    base_uri: str | None = None,
    wilayah: Sequence[str] | None = None,
    limit: int = 15,
) -> pl.DataFrame:
    """Mengambil Top-N rute zona jemput -> antar berdasarkan jumlah perjalanan."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_where_from_filters([("pu_borough", wilayah)])
    params.append(_clamp_limit(limit))

    sql = f"""
        SELECT
            pu_borough,
            pu_zone,
            do_borough,
            do_zone,
            pu_zone || ' -> ' || do_zone AS rute,
            trip_count,
            avg_fare,
            avg_distance,
            avg_duration,
            total_revenue
        FROM {from_expr}
        {where_sql}
        ORDER BY trip_count DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params)


def query_anomaly_summary(
    con: duckdb.DuckDBPyConnection,
    source: str = "anomaly_summary",
    base_uri: str | None = None,
    bulan: Sequence[str] | None = None,
    wilayah: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Menghitung total dan persentase anomali per wilayah."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_where_from_filters([("bulan", bulan), ("wilayah", wilayah)])

    sql = f"""
        SELECT
            wilayah,
            SUM(total_trips) AS total_trips,
            SUM(anom_tarif_tinggi) AS anom_tarif_tinggi,
            SUM(anom_kecepatan_tinggi) AS anom_kecepatan_tinggi,
            SUM(anom_macet_ekstrem) AS anom_macet_ekstrem,
            SUM(total_anomali) AS total_anomali,
            ROUND(SUM(total_anomali) * 100.0 / NULLIF(SUM(total_trips), 0), 2) AS anomaly_rate_pct
        FROM {from_expr}
        {where_sql}
        GROUP BY wilayah
        ORDER BY anomaly_rate_pct DESC
    """
    return _execute_to_polars(con, sql, params)


def query_anomaly_samples(
    con: duckdb.DuckDBPyConnection,
    source: str = "anomaly_samples",
    base_uri: str | None = None,
    wilayah: Sequence[str] | None = None,
    kategori_anomali: Sequence[str] | None = None,
    limit: int = 2000,
) -> pl.DataFrame:
    """Mengambil sampel sebaran anomali IsolationForest untuk scatter plot."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_where_from_filters(
        [("wilayah", wilayah), ("kategori_anomali", kategori_anomali)]
    )
    params.append(_clamp_limit(limit))

    sql = f"""
        SELECT
            bulan,
            wilayah,
            pu_zone,
            do_zone,
            jam,
            trip_distance,
            duration_min,
            fare_amount,
            speed_mph,
            fare_per_mile,
            anomaly_score,
            is_iforest_anomaly,
            kategori_anomali
        FROM {from_expr}
        {where_sql}
        ORDER BY anomaly_score DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params)


def query_model_metrics(
    con: duckdb.DuckDBPyConnection,
    source: str = "model_metrics",
    base_uri: str | None = None,
    target: str | None = None,
) -> pl.DataFrame:
    """Mengambil metrik evaluasi model regresi (RMSE, MAE, R2, MAPE)."""
    from_expr = resolve_source(source, base_uri)
    params: list[Any] = []
    where_sql = ""
    if target is not None:
        where_sql = "WHERE target = ?"
        params.append(target)

    sql = f"""
        SELECT
            target,
            model,
            rmse,
            mae,
            r2,
            mape_pct,
            train_rows,
            test_rows,
            train_seconds
        FROM {from_expr}
        {where_sql}
        ORDER BY target ASC, rmse ASC
    """
    return _execute_to_polars(con, sql, params)


def query_feature_importance(
    con: duckdb.DuckDBPyConnection,
    source: str = "model_feature_importance",
    base_uri: str | None = None,
    target: str = "Tarif (USD)",
) -> pl.DataFrame:
    """Mengambil permutation feature importance untuk target model tertentu."""
    from_expr = resolve_source(source, base_uri)
    sql = f"""
        SELECT
            target,
            fitur_kode,
            fitur,
            importance_mean,
            importance_std
        FROM {from_expr}
        WHERE target = ?
        ORDER BY importance_mean DESC
    """
    return _execute_to_polars(con, sql, [target])


def query_model_predictions(
    con: duckdb.DuckDBPyConnection,
    source: str = "model_predictions",
    base_uri: str | None = None,
    wilayah: Sequence[str] | None = None,
    limit: int = 2000,
) -> pl.DataFrame:
    """Mengambil sampel hasil prediksi vs aktual pada data uji Maret 2024."""
    from_expr = resolve_source(source, base_uri)
    where_sql, params = _build_where_from_filters([("wilayah", wilayah)])
    params.append(_clamp_limit(limit))

    sql = f"""
        SELECT
            wilayah,
            kategori_jarak,
            jam,
            trip_distance,
            actual_fare,
            predicted_fare,
            residual_fare,
            actual_duration,
            predicted_duration,
            residual_duration
        FROM {from_expr}
        {where_sql}
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params)


def query_data_quality(
    con: duckdb.DuckDBPyConnection,
    source: str = "data_quality_stats",
    base_uri: str | None = None,
) -> pl.DataFrame:
    """Mengambil statistik audit pembersihan data per tahap."""
    from_expr = resolve_source(source, base_uri)
    sql = f"""
        SELECT
            urutan,
            tahap,
            jumlah_baris,
            persentase_tersisa
        FROM {from_expr}
        ORDER BY urutan ASC
    """
    return _execute_to_polars(con, sql)
