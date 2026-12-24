import os
from pathlib import Path

import duckdb
import polars as pl


def _atomic_copy(con: duckdb.DuckDBPyConnection, sql: str, target_path: Path) -> None:
    tmp_path = target_path.with_suffix(".parquet.tmp")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY ({sql}) TO '{tmp_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    os.replace(tmp_path, target_path)


def bangun_indeks_iklim(indeks_csv: Path, output_parquet: Path) -> pl.DataFrame:
    df = pl.read_csv(indeks_csv)
    df_out = (
        df.with_columns(
            pl.col("tahun").cast(pl.Int16),
            pl.col("bulan").cast(pl.Int16),
            pl.col("oni").cast(pl.Float64),
            pl.col("dmi").cast(pl.Float64),
        )
        .with_columns(
            pl.when(pl.col("oni") >= 0.5)
            .then(pl.lit("El Niño"))
            .when(pl.col("oni") <= -0.5)
            .then(pl.lit("La Niña"))
            .otherwise(pl.lit("Netral"))
            .alias("fase_enso"),
            pl.when(pl.col("dmi") >= 0.4)
            .then(pl.lit("IOD positif"))
            .when(pl.col("dmi") <= -0.4)
            .then(pl.lit("IOD negatif"))
            .otherwise(pl.lit("Netral"))
            .alias("fase_iod"),
        )
        .sort(["tahun", "bulan"])
    )
    tmp_path = output_parquet.with_suffix(".parquet.tmp")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    df_out.write_parquet(tmp_path)
    os.replace(tmp_path, output_parquet)
    return df_out


def bangun_semua_agregat(
    con: duckdb.DuckDBPyConnection,
    bersih_dir: Path,
    ref_parquet: Path,
    indeks_csv: Path,
    agregat_dir: Path,
) -> None:
    agregat_dir.mkdir(parents=True, exist_ok=True)
    indeks_parquet = agregat_dir / "indeks_iklim.parquet"
    if indeks_csv.exists():
        bangun_indeks_iklim(indeks_csv, indeks_parquet)

    bersih_glob = (bersih_dir / "*" / "*.parquet").as_posix()

    _atomic_copy(
        con,
        f"""
        WITH per_grid AS (
            SELECT
                tahun,
                bulan,
                provinsi,
                pulau,
                grid_id,
                SUM(hujan_mm) AS hujan_grid,
                SUM(CASE WHEN hujan_mm >= 1.0 THEN 1.0 ELSE 0.0 END) AS hari_hujan_grid,
                MAX(periode_kering_hari) AS kering_maks_grid,
                SUM(neraca_air_mm) AS neraca_grid,
                AVG(tmean) AS tmean_grid
            FROM read_parquet('{bersih_glob}', hive_partitioning=true)
            GROUP BY tahun, bulan, provinsi, pulau, grid_id
        ),
        bulanan AS (
            SELECT
                tahun,
                bulan,
                provinsi,
                pulau,
                AVG(hujan_grid) AS hujan_mm,
                AVG(hari_hujan_grid) AS hari_hujan,
                MAX(kering_maks_grid) AS periode_kering_maks,
                AVG(neraca_grid) AS neraca_air_mm,
                AVG(tmean_grid) AS tmean,
                CAST(COUNT(DISTINCT grid_id) AS INTEGER) AS n_titik
            FROM per_grid
            GROUP BY tahun, bulan, provinsi, pulau
        )
        SELECT
            *,
            AVG(hujan_mm) OVER (PARTITION BY provinsi, bulan) AS baseline_mean,
            STDDEV_SAMP(hujan_mm) OVER (PARTITION BY provinsi, bulan) AS baseline_std,
            CASE
                WHEN STDDEV_SAMP(hujan_mm) OVER (PARTITION BY provinsi, bulan) > 0
                THEN (hujan_mm - AVG(hujan_mm) OVER (PARTITION BY provinsi, bulan))
                     / STDDEV_SAMP(hujan_mm) OVER (PARTITION BY provinsi, bulan)
                ELSE 0.0
            END AS z_hujan,
            CASE
                WHEN AVG(hujan_mm) OVER (PARTITION BY provinsi, bulan) > 0
                THEN (hujan_mm / AVG(hujan_mm) OVER (PARTITION BY provinsi, bulan)) * 100.0
                ELSE 100.0
            END AS pct_normal
        FROM bulanan
        ORDER BY tahun, bulan, provinsi
        """,
        agregat_dir / "bulanan_prov.parquet",
    )

    indeks_join = (
        f"LEFT JOIN read_parquet('{indeks_parquet.as_posix()}') i ON b.tahun = i.tahun AND b.bulan = i.bulan"
        if indeks_parquet.exists()
        else ""
    )
    indeks_cols = (
        ", i.oni, i.dmi, i.fase_enso, i.fase_iod"
        if indeks_parquet.exists()
        else ", NULL::DOUBLE AS oni, NULL::DOUBLE AS dmi, NULL::VARCHAR AS fase_enso, NULL::VARCHAR AS fase_iod"
    )

    _atomic_copy(
        con,
        f"""
        WITH per_grid AS (
            SELECT
                tahun,
                bulan,
                pulau,
                grid_id,
                SUM(hujan_mm) AS hujan_grid,
                SUM(CASE WHEN hujan_mm >= 1.0 THEN 1.0 ELSE 0.0 END) AS hari_hujan_grid,
                MAX(periode_kering_hari) AS kering_maks_grid,
                SUM(neraca_air_mm) AS neraca_grid,
                AVG(tmean) AS tmean_grid
            FROM read_parquet('{bersih_glob}', hive_partitioning=true)
            GROUP BY tahun, bulan, pulau, grid_id
        ),
        bulanan AS (
            SELECT
                tahun,
                bulan,
                pulau,
                AVG(hujan_grid) AS hujan_mm,
                AVG(hari_hujan_grid) AS hari_hujan,
                MAX(kering_maks_grid) AS periode_kering_maks,
                AVG(neraca_grid) AS neraca_air_mm,
                AVG(tmean_grid) AS tmean,
                CAST(COUNT(DISTINCT grid_id) AS INTEGER) AS n_titik
            FROM per_grid
            GROUP BY tahun, bulan, pulau
        ),
        berbasis AS (
            SELECT
                *,
                AVG(hujan_mm) OVER (PARTITION BY pulau, bulan) AS baseline_mean,
                STDDEV_SAMP(hujan_mm) OVER (PARTITION BY pulau, bulan) AS baseline_std,
                CASE
                    WHEN STDDEV_SAMP(hujan_mm) OVER (PARTITION BY pulau, bulan) > 0
                    THEN (hujan_mm - AVG(hujan_mm) OVER (PARTITION BY pulau, bulan))
                         / STDDEV_SAMP(hujan_mm) OVER (PARTITION BY pulau, bulan)
                    ELSE 0.0
                END AS z_hujan,
                CASE
                    WHEN AVG(hujan_mm) OVER (PARTITION BY pulau, bulan) > 0
                    THEN (hujan_mm / AVG(hujan_mm) OVER (PARTITION BY pulau, bulan)) * 100.0
                    ELSE 100.0
                END AS pct_normal
            FROM bulanan
        )
        SELECT b.* {indeks_cols}
        FROM berbasis b
        {indeks_join}
        ORDER BY b.tahun, b.bulan, b.pulau
        """,
        agregat_dir / "bulanan_pulau.parquet",
    )

    _atomic_copy(
        con,
        f"""
        SELECT
            tanggal,
            tahun,
            bulan,
            pulau,
            AVG(hujan_mm) AS hujan_mm,
            AVG(CASE WHEN periode_kering_hari >= 30 THEN 100.0 ELSE 0.0 END) AS pct_kering_30d,
            AVG(neraca_air_30d) AS neraca_air_30d,
            CAST(COUNT(DISTINCT grid_id) AS INTEGER) AS n_titik
        FROM read_parquet('{bersih_glob}', hive_partitioning=true)
        GROUP BY tanggal, tahun, bulan, pulau
        ORDER BY tanggal, pulau
        """,
        agregat_dir / "harian_pulau.parquet",
    )

    _atomic_copy(
        con,
        f"""
        WITH per_grid AS (
            SELECT
                tahun,
                bulan,
                grid_id,
                SUM(hujan_mm) AS hujan_mm,
                MAX(periode_kering_hari) AS periode_kering_maks,
                SUM(neraca_air_mm) AS neraca_air_mm,
                AVG(tmean) AS tmean
            FROM read_parquet('{bersih_glob}', hive_partitioning=true)
            GROUP BY tahun, bulan, grid_id
        )
        SELECT
            g.tahun,
            g.bulan,
            g.grid_id,
            r.latitude,
            r.longitude,
            r.provinsi,
            r.pulau,
            g.hujan_mm,
            g.periode_kering_maks,
            g.neraca_air_mm,
            g.tmean,
            AVG(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan) AS baseline_mean,
            STDDEV_SAMP(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan) AS baseline_std,
            CASE
                WHEN STDDEV_SAMP(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan) > 0
                THEN (g.hujan_mm - AVG(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan))
                     / STDDEV_SAMP(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan)
                ELSE 0.0
            END AS z_hujan,
            CASE
                WHEN AVG(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan) > 0
                THEN (g.hujan_mm / AVG(g.hujan_mm) OVER (PARTITION BY g.grid_id, g.bulan)) * 100.0
                ELSE 100.0
            END AS pct_normal
        FROM per_grid g
        LEFT JOIN read_parquet('{ref_parquet.as_posix()}') r
            ON g.grid_id = r.grid_id
        ORDER BY g.tahun, g.bulan, g.grid_id
        """,
        agregat_dir / "bulanan_grid.parquet",
    )

    _atomic_copy(
        con,
        f"""
        WITH berambang AS (
            SELECT
                grid_id,
                tanggal,
                tahun,
                bulan,
                provinsi,
                pulau,
                hujan_mm,
                QUANTILE_CONT(hujan_mm, 0.99) OVER (PARTITION BY grid_id) AS ambang_p99
            FROM read_parquet('{bersih_glob}', hive_partitioning=true)
        )
        SELECT
            grid_id,
            tanggal,
            tahun,
            bulan,
            provinsi,
            pulau,
            hujan_mm,
            ambang_p99
        FROM berambang
        WHERE hujan_mm > ambang_p99 AND hujan_mm > 0
        ORDER BY hujan_mm DESC, tanggal DESC
        """,
        agregat_dir / "hujan_ekstrem.parquet",
    )

