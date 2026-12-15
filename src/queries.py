from pathlib import Path

import duckdb
import polars as pl


DATA_FILE = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "processed"
    / "population_grid.parquet"
)


HF_DATA_URL = (
    "hf://datasets/SYIFASATRIO/"
    "nusa-data-population-indonesia/population_grid.parquet"
)


def _execute_to_polars(query, params=None):
    con = duckdb.connect(database=":memory:")

    try:
        if DATA_FILE.exists():
            data_source = str(DATA_FILE)
        else:
            con.execute("INSTALL httpfs")
            con.execute("LOAD httpfs")
            data_source = HF_DATA_URL

        safe_source = data_source.replace("'", "''")

        con.execute(
            f"CREATE VIEW population_grid AS "
            f"SELECT * FROM read_parquet('{safe_source}')"
        )

        result = con.sql(query, params=params or []).to_arrow_table()
        return pl.from_arrow(result)

    finally:
        con.close()

def query_ringkasan_tahunan():
    """Ringkasan estimasi populasi untuk setiap tahun."""

    query = """
        SELECT
            year,
            COUNT(*) AS jumlah_grid,
            SUM(population_sum) AS total_populasi,
            AVG(population_mean) AS rata_rata_grid,
            AVG(pixel_count) AS rata_rata_piksel
        FROM population_grid
        GROUP BY year
        ORDER BY year
    """

    return _execute_to_polars(query)


def query_kpi(year=2020):
    """Menghitung KPI untuk tahun terpilih."""

    query = """
        SELECT
            COUNT(*) AS jumlah_grid,
            SUM(population_sum) AS total_populasi,
            AVG(population_sum) AS rata_rata_populasi_grid,
            MAX(population_sum) AS populasi_grid_tertinggi
        FROM population_grid
        WHERE year = ?
    """

    return _execute_to_polars(query, [year])


def query_grid(year=2020):
    """Mengambil seluruh data grid untuk tahun terpilih."""

    query = """
        SELECT
            year,
            grid_row,
            grid_col,
            longitude,
            latitude,
            population_sum,
            pixel_count,
            population_mean
        FROM population_grid
        WHERE year = ?
        ORDER BY population_sum DESC
    """

    return _execute_to_polars(query, [year])


def query_top_grid(year=2020, limit=10):
    """Mengambil grid dengan estimasi populasi tertinggi."""

    query = """
        SELECT
            year,
            longitude,
            latitude,
            population_sum,
            population_mean,
            pixel_count
        FROM population_grid
        WHERE year = ?
        ORDER BY population_sum DESC
        LIMIT ?
    """

    return _execute_to_polars(query, [year, limit])


def query_distribusi(year=2020):
    """Mengelompokkan grid berdasarkan estimasi populasi."""

    query = """
        SELECT
            CASE
                WHEN population_sum < 1 THEN '< 1'
                WHEN population_sum < 10 THEN '1 - 10'
                WHEN population_sum < 100 THEN '10 - 100'
                ELSE '>= 100'
            END AS kategori,
            COUNT(*) AS jumlah_grid,
            SUM(population_sum) AS total_populasi
        FROM population_grid
        WHERE year = ?
        GROUP BY kategori
        ORDER BY
            CASE kategori
                WHEN '< 1' THEN 1
                WHEN '1 - 10' THEN 2
                WHEN '10 - 100' THEN 3
                ELSE 4
            END
    """

    return _execute_to_polars(query, [year])


def hitung_moving_average_polars(df, window_size=2):
    """Menghitung moving average dari ringkasan tahunan."""

    return (
        df.sort("year")
        .with_columns(
            pl.col("total_populasi")
            .rolling_mean(window_size=window_size)
            .alias("moving_average")
        )
    )


def deteksi_anomali_iqr_polars(df):
    """Mendeteksi grid ekstrem berdasarkan metode IQR."""

    if df.is_empty():
        return df

    q1 = df.select(
        pl.col("population_sum").quantile(0.25)
    ).item()

    q3 = df.select(
        pl.col("population_sum").quantile(0.75)
    ).item()

    iqr = q3 - q1
    batas_bawah = q1 - 1.5 * iqr
    batas_atas = q3 + 1.5 * iqr

    return df.filter(
        (pl.col("population_sum") < batas_bawah)
        | (pl.col("population_sum") > batas_atas)
    )


# DEMO NUSA DATA
if __name__ == "__main__":
    print("\\n" + "=" * 65)
    print("NUSA DATA - DEMO ANALISIS POPULASI INDONESIA")
    print("=" * 65)

    print("\\n[1] RINGKASAN POPULASI TAHUNAN")
    tahunan = query_ringkasan_tahunan()
    print(tahunan)

    print("\\n[2] KPI POPULASI TAHUN 2020")
    kpi = query_kpi(2020)
    print(kpi)

    print("\\n[3] LIMA GRID DENGAN POPULASI TERTINGGI (2020)")
    top = query_top_grid(2020, 5)
    print(top)

    print("\\n[4] DISTRIBUSI POPULASI PER KATEGORI (2020)")
    distribusi = query_distribusi(2020)
    print(distribusi)

    print("\\n[5] MOVING AVERAGE POPULASI TAHUNAN")
    moving = hitung_moving_average_polars(tahunan, window_size=2)
    print(moving)

    print("\\n[6] DETEKSI ANOMALI GRID DENGAN METODE IQR (2020)")
    grid = query_grid(2020)
    anomali = deteksi_anomali_iqr_polars(grid)
    print("Jumlah grid yang terdeteksi sebagai anomali:", anomali.height)
    print(anomali.head(10))

    print("\\n" + "=" * 65)
    print("DEMO SELESAI")
    print("=" * 65)
