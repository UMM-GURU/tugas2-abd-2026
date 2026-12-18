import os
from typing import List, Optional, Tuple
import duckdb
import polars as pl

# Path lokal (prioritas saat pengembangan) & fallback HuggingFace Datasets saat deploy
LOCAL_PARQUET_PATH = "data/indonesian_news_clean.parquet"
HF_PARQUET_URL = "hf://datasets/RevaTrisdianto/indonesian-news-clean/indonesian_news_clean.parquet"


def get_dataset_source() -> str:
    """Mengembalikan path Parquet lokal jika tersedia, atau URL hf:// untuk deployment."""
    if os.path.exists(LOCAL_PARQUET_PATH):
        return f"read_parquet('{LOCAL_PARQUET_PATH}')"
    return f"read_parquet('{HF_PARQUET_URL}')"


def _execute_to_polars(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    params: Optional[List[object]] = None,
) -> pl.DataFrame:
    """Helper eksekusi kueri SQL berparameter DuckDB ke Polars DataFrame lintas versi."""
    if params:
        try:
            return con.execute(sql, params).pl()
        except (AttributeError, Exception):
            return pl.from_arrow(con.execute(sql, params).arrow())
    try:
        return con.sql(sql).pl()
    except (AttributeError, Exception):
        return pl.from_arrow(con.execute(sql).arrow())


def _build_news_where_clause(
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
) -> Tuple[str, List[object]]:
    """Membangun klausa WHERE beserta daftar parameter (?) secara aman."""
    conditions: List[str] = ["1=1"]
    params: List[object] = []

    if sources:
        placeholders = ", ".join(["?"] * len(sources))
        conditions.append(f"source IN ({placeholders})")
        params.extend(sources)

    if kanals:
        placeholders = ", ".join(["?"] * len(kanals))
        conditions.append(f"kanal IN ({placeholders})")
        params.extend(kanals)

    if date_range and len(date_range) == 2:
        conditions.append("CAST(date AS DATE) BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)")
        params.extend([str(date_range[0]), str(date_range[1])])

    if keyword and keyword.strip():
        conditions.append("LOWER(title) LIKE ?")
        params.append(f"%{keyword.strip().lower()}%")

    return " AND ".join(conditions), params


# ==============================================================================
# KUERI UTAMA DASHBOARD BERITA INDONESIA (PARAMETERIZED DUCKDB QUERIES)
# ==============================================================================


def query_opsi_filter(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
) -> dict:
    """Mengambil daftar unik portal media, kanal, dan rentang tanggal untuk widget sidebar."""
    src = source_expr or get_dataset_source()
    sources_df = _execute_to_polars(
        con,
        f"SELECT source, COUNT(*) AS cnt FROM {src} GROUP BY source ORDER BY cnt DESC",
    )
    kanals_df = _execute_to_polars(
        con,
        f"SELECT kanal, COUNT(*) AS cnt FROM {src} GROUP BY kanal ORDER BY cnt DESC LIMIT 30",
    )
    date_df = _execute_to_polars(
        con,
        f"SELECT MIN(CAST(date AS DATE)) AS min_date, MAX(CAST(date AS DATE)) AS max_date FROM {src}",
    )
    return {
        "sources": sources_df["source"].to_list(),
        "kanals": kanals_df["kanal"].to_list(),
        "min_date": date_df["min_date"][0],
        "max_date": date_df["max_date"][0],
    }


def query_kpi_berita(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
) -> pl.DataFrame:
    """Menghitung metrik KPI utama dashboard langsung di dalam DuckDB."""
    src = source_expr or get_dataset_source()
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        WITH harian AS (
            SELECT CAST(date AS DATE) AS tgl, COUNT(*) AS vol
            FROM {src}
            WHERE {where_sql}
            GROUP BY 1
        )
        SELECT
            (SELECT COUNT(*) FROM {src} WHERE {where_sql}) AS total_artikel,
            (SELECT COUNT(DISTINCT source) FROM {src} WHERE {where_sql}) AS total_portal,
            (SELECT COALESCE(ROUND(AVG(jumlah_kata), 1), 0) FROM {src} WHERE {where_sql}) AS rata_kata,
            (SELECT COALESCE(MAX(vol), 0) FROM harian) AS puncak_harian
    """
    return _execute_to_polars(con, sql, params * 4)


def query_tren_berita(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    interval: str = "DAY",
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
) -> pl.DataFrame:
    """Mengagregasi tren volume publikasi & rata-rata kata berdasarkan interval waktu."""
    src = source_expr or get_dataset_source()
    unit = interval.split()[-1].upper()
    if unit not in {"DAY", "WEEK", "MONTH", "YEAR"}:
        unit = "DAY"
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        SELECT
            date_trunc('{unit.lower()}', date) AS periode_waktu,
            COUNT(*) AS volume_artikel,
            ROUND(AVG(jumlah_kata), 2) AS rata_kata
        FROM {src}
        WHERE {where_sql}
        GROUP BY 1
        ORDER BY 1 ASC
    """
    return _execute_to_polars(con, sql, params)


def query_perbandingan_portal(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
    top_n: int = 15,
) -> pl.DataFrame:
    """Mengagregasi produktivitas dan statistik panjang kata per portal media."""
    src = source_expr or get_dataset_source()
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        SELECT
            source,
            COUNT(*) AS total_artikel,
            ROUND(AVG(jumlah_kata), 1) AS rata_kata,
            MEDIAN(jumlah_kata) AS median_kata,
            QUANTILE_CONT(jumlah_kata, 0.25) AS q1_kata,
            QUANTILE_CONT(jumlah_kata, 0.75) AS q3_kata,
            MAX(jumlah_kata) AS max_kata
        FROM {src}
        WHERE {where_sql}
        GROUP BY source
        ORDER BY total_artikel DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params + [top_n])


def query_distribusi_kanal(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
    top_n: int = 12,
) -> pl.DataFrame:
    """Menghitung proporsi dan jumlah artikel per kanal/rubrik berita."""
    src = source_expr or get_dataset_source()
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        WITH total_cte AS (
            SELECT COUNT(*) AS grand_total FROM {src} WHERE {where_sql}
        )
        SELECT
            b.kanal,
            COUNT(*) AS jumlah_artikel,
            ROUND(COUNT(*) * 100.0 / NULLIF(t.grand_total, 0), 2) AS persentase
        FROM {src} b, total_cte t
        WHERE {where_sql}
        GROUP BY b.kanal, t.grand_total
        ORDER BY jumlah_artikel DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params * 2 + [top_n])


def query_heatmap_waktu_publikasi(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
) -> pl.DataFrame:
    """Mengagregasi pola publikasi berdasarkan hari dalam seminggu (0=Minggu..6=Sabtu) dan jam."""
    src = source_expr or get_dataset_source()
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        SELECT
            EXTRACT(DOW FROM date)::INTEGER AS hari_ke,
            EXTRACT(HOUR FROM date)::INTEGER AS jam,
            COUNT(*) AS volume_artikel
        FROM {src}
        WHERE {where_sql}
        GROUP BY 1, 2
        ORDER BY 1 ASC, 2 ASC
    """
    return _execute_to_polars(con, sql, params)


def query_sampel_artikel(
    con: duckdb.DuckDBPyConnection,
    source_expr: Optional[str] = None,
    sources: Optional[List[str]] = None,
    kanals: Optional[List[str]] = None,
    date_range: Optional[Tuple[str, str]] = None,
    keyword: Optional[str] = None,
    limit: int = 100,
) -> pl.DataFrame:
    """Mengambil cuplikan artikel terfilter secara terbatas (maks 100 baris) agar hemat RAM."""
    src = source_expr or get_dataset_source()
    where_sql, params = _build_news_where_clause(sources, kanals, date_range, keyword)
    sql = f"""
        SELECT
            date AS waktu_publikasi,
            source AS portal,
            kanal,
            title AS judul,
            jumlah_kata,
            summary AS ringkasan,
            url
        FROM {src}
        WHERE {where_sql}
        ORDER BY date DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params + [limit])


# ==============================================================================
# FUNGSI TRANSFORMASI POLARS & FUNGSI BAWAAN TEMPLATE
# ==============================================================================


def hitung_moving_average_polars(
    df: pl.DataFrame,
    col_name: str = "volume_artikel",
    window_size: int = 7,
) -> pl.DataFrame:
    """Menghitung rata-rata bergerak (moving average) menggunakan Polars Expressions."""
    if df.is_empty():
        return df.with_columns(pl.lit(None).cast(pl.Float64).alias(f"ma_{window_size}d"))
    return df.with_columns(
        pl.col(col_name)
        .rolling_mean(window_size=window_size, min_periods=1)
        .round(2)
        .alias(f"ma_{window_size}d")
    )


def deteksi_anomali_iqr_polars(
    df: pl.DataFrame,
    col_name: str = "volume_artikel",
    multiplier: float = 1.5,
) -> pl.DataFrame:
    """Mendeteksi data pencilan (outlier) menggunakan metode IQR di Polars."""
    if df.is_empty():
        return df.with_columns(pl.lit(False).alias("is_outlier"))
    q1 = df[col_name].quantile(0.25)
    q3 = df[col_name].quantile(0.75)
    iqr = (q3 or 0) - (q1 or 0)
    lower_bound = (q1 or 0) - (multiplier * iqr)
    upper_bound = (q3 or 0) + (multiplier * iqr)

    return df.with_columns(
        ((pl.col(col_name) < lower_bound) | (pl.col(col_name) > upper_bound)).alias("is_outlier")
    )


def query_ringkasan_wilayah(con: duckdb.DuckDBPyConnection, table_name: str = "transaksi") -> pl.DataFrame:
    sql = f"""
        SELECT
            wilayah,
            COUNT(*) AS total_transaksi,
            ROUND(AVG(nilai_metrik), 2) AS rata_rata_metrik,
            ROUND(MIN(nilai_metrik), 2) AS nilai_minimum,
            ROUND(MAX(nilai_metrik), 2) AS nilai_maksimum,
            ROUND(SUM(nilai_metrik), 2) AS total_metrik
        FROM {table_name}
        GROUP BY wilayah
        ORDER BY total_transaksi DESC;
    """
    return _execute_to_polars(con, sql)


def query_agregasi_temporal(
    con: duckdb.DuckDBPyConnection,
    table_name: str = "transaksi",
    time_col: str = "tanggal",
    interval: str = "1 DAY",
) -> pl.DataFrame:
    sql = f"""
        SELECT
            date_trunc('{interval.split()[-1].lower()}', {time_col}) AS periode_waktu,
            COUNT(*) AS volume,
            ROUND(AVG(nilai_metrik), 2) AS rata_nilai,
            ROUND(SUM(nilai_metrik), 2) AS total_nilai
        FROM {table_name}
        GROUP BY 1
        ORDER BY 1 ASC;
    """
    return _execute_to_polars(con, sql)


def query_distribusi_kategori(con: duckdb.DuckDBPyConnection, table_name: str = "transaksi") -> pl.DataFrame:
    sql = f"""
        WITH hitung_total AS (
            SELECT COUNT(*) AS grand_total FROM {table_name}
        )
        SELECT
            t.kategori,
            COUNT(*) AS jumlah_item,
            ROUND(COUNT(*) * 100.0 / h.grand_total, 2) AS persentase_kontribusi,
            ROUND(AVG(t.nilai_metrik), 2) AS rata_rata
        FROM {table_name} t, hitung_total h
        GROUP BY t.kategori, h.grand_total
        ORDER BY jumlah_item DESC;
    """
    return _execute_to_polars(con, sql)


def query_top_n(
    con: duckdb.DuckDBPyConnection,
    table_name: str = "transaksi",
    group_col: str = "wilayah",
    metric_col: str = "nilai_metrik",
    n: int = 10,
) -> pl.DataFrame:
    sql = f"""
        SELECT
            {group_col},
            COUNT(*) AS total_frekuensi,
            ROUND(SUM({metric_col}), 2) AS akumulasi_metrik
        FROM {table_name}
        GROUP BY {group_col}
        ORDER BY akumulasi_metrik DESC
        LIMIT {n};
    """
    return _execute_to_polars(con, sql)