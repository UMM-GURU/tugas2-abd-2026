import os
from pathlib import Path
from typing import Optional, Sequence

import duckdb
import polars as pl

DEFAULT_HF_REPO = os.environ.get("HF_DATASET_REPO", "theworldisugly/agroklimat-indonesia")
DEFAULT_BASE_PATH = f"hf://datasets/{DEFAULT_HF_REPO}"

VALID_VARIABEL = {
    "hujan": "hujan_mm",
    "neraca": "neraca_air_mm",
    "suhu": "tmean",
}

MUSIM_BULAN = {
    "DJF": [12, 1, 2],
    "MAM": [3, 4, 5],
    "JJA": [6, 7, 8],
    "SON": [9, 10, 11],
}


def _resolve_base(base_path: Optional[str | Path]) -> str:
    if base_path is None:
        return os.environ.get("AGROKLIMAT_BASE_PATH", DEFAULT_BASE_PATH)
    if isinstance(base_path, Path):
        return base_path.as_posix()
    return str(base_path).rstrip("/")


def _sumber_tabel(base_path: Optional[str | Path], subpath: str) -> str:
    base = _resolve_base(base_path)
    return f"{base}/{subpath}"


def get_koneksi(memory_limit: str = "400MB", use_httpfs: bool = True) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{memory_limit}'")
    if use_httpfs:
        try:
            con.execute("LOAD httpfs")
        except Exception:
            con.execute("INSTALL httpfs")
            con.execute("LOAD httpfs")
    return con


def _execute_to_polars(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    params: Optional[Sequence] = None,
) -> pl.DataFrame:
    cur = con.cursor()
    try:
        return cur.sql(sql, params=list(params or [])).pl()
    finally:
        cur.close()


def validasi_variabel(variabel: str) -> str:
    if variabel not in VALID_VARIABEL:
        raise ValueError(
            f"Variabel '{variabel}' tidak valid. Pilihan: {list(VALID_VARIABEL.keys())}"
        )
    return VALID_VARIABEL[variabel]


def bangun_filter(
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    sembunyikan_cakupan_rendah: bool = False,
    alias: str = "",
) -> tuple[str, list]:
    prefix = f"{alias}." if alias else ""
    klausa = []
    params: list = []

    if pulau:
        ph = ", ".join(["?"] * len(pulau))
        klausa.append(f"{prefix}pulau IN ({ph})")
        params.extend(list(pulau))

    if provinsi:
        ph = ", ".join(["?"] * len(provinsi))
        klausa.append(f"{prefix}provinsi IN ({ph})")
        params.extend(list(provinsi))

    if bulan_awal is not None:
        ym_awal = int(bulan_awal[0]) * 100 + int(bulan_awal[1])
        klausa.append(f"(CAST({prefix}tahun AS INTEGER) * 100 + {prefix}bulan) >= ?")
        params.append(ym_awal)

    if bulan_akhir is not None:
        ym_akhir = int(bulan_akhir[0]) * 100 + int(bulan_akhir[1])
        klausa.append(f"(CAST({prefix}tahun AS INTEGER) * 100 + {prefix}bulan) <= ?")
        params.append(ym_akhir)

    if musim and musim in MUSIM_BULAN:
        bln_list = MUSIM_BULAN[musim]
        ph = ", ".join(["?"] * len(bln_list))
        klausa.append(f"{prefix}bulan IN ({ph})")
        params.extend(bln_list)

    if sembunyikan_cakupan_rendah:
        klausa.append(f"{prefix}n_titik >= 5")

    where_sql = f"WHERE {' AND '.join(klausa)}" if klausa else ""
    return where_sql, params


def query_ref_wilayah(
    con: duckdb.DuckDBPyConnection,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path = _sumber_tabel(base_path, "agregat/ref_wilayah.parquet")
    sql = f"""
        SELECT grid_id, latitude, longitude, provinsi, pulau, elevasi_m, n_titik_prov, cakupan_rendah
        FROM read_parquet('{path}')
        ORDER BY pulau, provinsi, grid_id
    """
    return _execute_to_polars(con, sql)


def query_indeks_iklim(
    con: duckdb.DuckDBPyConnection,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path = _sumber_tabel(base_path, "agregat/indeks_iklim.parquet")
    where_sql, params = bangun_filter(bulan_awal=bulan_awal, bulan_akhir=bulan_akhir)
    sql = f"""
        SELECT tahun, bulan, oni, dmi, fase_enso, fase_iod
        FROM read_parquet('{path}')
        {where_sql}
        ORDER BY tahun, bulan
    """
    return _execute_to_polars(con, sql, params)


def query_kpi(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    sembunyikan_cakupan_rendah: bool = False,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_prov = _sumber_tabel(base_path, "agregat/bulanan_prov.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
        sembunyikan_cakupan_rendah=sembunyikan_cakupan_rendah,
    )
    sql = f"""
        SELECT
            ROUND(AVG(pct_normal), 1) AS pct_normal_rata,
            ROUND(AVG(z_hujan), 2) AS z_hujan_rata,
            MAX(periode_kering_maks) AS periode_kering_terpanjang,
            COUNT(*) AS jumlah_baris
        FROM read_parquet('{path_prov}')
        {where_sql}
    """
    return _execute_to_polars(con, sql, params)


def query_tren_bulanan(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    variabel: str = "hujan",
    sembunyikan_cakupan_rendah: bool = False,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    kolom_var = validasi_variabel(variabel)
    path_prov = _sumber_tabel(base_path, "agregat/bulanan_prov.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
        sembunyikan_cakupan_rendah=sembunyikan_cakupan_rendah,
    )
    sql = f"""
        SELECT
            tahun,
            bulan,
            pulau,
            AVG({kolom_var}) AS nilai_metrik,
            AVG(baseline_mean) AS baseline_mean,
            AVG(baseline_std) AS baseline_std,
            AVG(z_hujan) AS z_hujan,
            AVG(pct_normal) AS pct_normal
        FROM read_parquet('{path_prov}')
        {where_sql}
        GROUP BY tahun, bulan, pulau
        ORDER BY pulau, tahun, bulan
    """
    df = _execute_to_polars(con, sql, params)
    if df.height == 0:
        return df.with_columns(
            pl.lit(None, dtype=pl.Float64).alias("ma_3b"),
            pl.lit(None, dtype=pl.Utf8).alias("sifat_hujan"),
        )
    return df.with_columns(
        pl.col("nilai_metrik")
        .rolling_mean(window_size=3, min_samples=1)
        .over("pulau")
        .round(2)
        .alias("ma_3b"),
        pl.when(pl.col("pct_normal") < 85.0)
        .then(pl.lit("Bawah Normal"))
        .when(pl.col("pct_normal") <= 115.0)
        .then(pl.lit("Normal"))
        .otherwise(pl.lit("Atas Normal"))
        .alias("sifat_hujan"),
    )


def hitung_korelasi_lag(
    df_tren_pulau: pl.DataFrame,
    df_iklim: pl.DataFrame,
    max_lag: int = 6,
) -> pl.DataFrame:
    df = (
        df_tren_pulau.join(
            df_iklim.select(["tahun", "bulan", "oni", "dmi"]),
            on=["tahun", "bulan"],
            how="inner",
        )
        .sort(["pulau", "tahun", "bulan"])
    )
    hasil = []
    for nama_pulau in df["pulau"].unique().sort().to_list():
        sub = df.filter(pl.col("pulau") == nama_pulau)
        for indeks in ["oni", "dmi"]:
            best_lag = 0
            best_corr = None
            for lag in range(0, max_lag + 1):
                shifted = sub.with_columns(
                    pl.col(indeks).shift(lag).alias("_indeks_lag")
                ).drop_nulls(subset=["_indeks_lag", "z_hujan"])
                if shifted.height < 3:
                    continue
                corr = shifted.select(pl.corr("z_hujan", "_indeks_lag")).item()
                if corr is not None and (best_corr is None or abs(corr) > abs(best_corr)):
                    best_corr = round(float(corr), 3)
                    best_lag = lag
            hasil.append(
                {
                    "pulau": nama_pulau,
                    "indeks": indeks.upper(),
                    "lag_terbaik": best_lag,
                    "korelasi": best_corr,
                }
            )
    return pl.DataFrame(hasil)


def query_heatmap_anomali(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    sembunyikan_cakupan_rendah: bool = False,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_prov = _sumber_tabel(base_path, "agregat/bulanan_prov.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
        sembunyikan_cakupan_rendah=sembunyikan_cakupan_rendah,
    )
    sql = f"""
        SELECT
            tahun,
            bulan,
            provinsi,
            pulau,
            z_hujan,
            pct_normal,
            periode_kering_maks,
            n_titik
        FROM read_parquet('{path_prov}')
        {where_sql}
        ORDER BY tahun, bulan, provinsi
    """
    return _execute_to_polars(con, sql, params)


def pivot_heatmap_polars(df: pl.DataFrame) -> pl.DataFrame:
    if df.height == 0:
        return df
    df_ym = df.with_columns(
        (
            pl.col("tahun").cast(pl.Utf8)
            + "-"
            + pl.col("bulan").cast(pl.Utf8).str.zfill(2)
        ).alias("ym")
    )
    return df_ym.pivot(on="ym", index="provinsi", values="z_hujan")


def query_peta_grid(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_grid = _sumber_tabel(base_path, "agregat/bulanan_grid.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
    )
    sql = f"""
        SELECT
            tahun,
            bulan,
            grid_id,
            latitude,
            longitude,
            provinsi,
            pulau,
            hujan_mm,
            z_hujan,
            pct_normal,
            periode_kering_maks
        FROM read_parquet('{path_grid}')
        {where_sql}
        ORDER BY tahun, bulan, grid_id
    """
    return _execute_to_polars(con, sql, params)


def query_seri_harian_grid(
    con: duckdb.DuckDBPyConnection,
    grid_id: str,
    tahun_awal: int = 2016,
    tahun_akhir: int = 2025,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_bersih = _sumber_tabel(base_path, "bersih/*/*.parquet")
    sql = f"""
        SELECT
            tanggal,
            grid_id,
            provinsi,
            pulau,
            hujan_mm,
            hujan_30d,
            periode_kering_hari,
            neraca_air_30d,
            tmean,
            flag_warmup
        FROM read_parquet('{path_bersih}', hive_partitioning=true)
        WHERE grid_id = ? AND tahun BETWEEN ? AND ?
        ORDER BY tanggal
    """
    return _execute_to_polars(con, sql, [grid_id, int(tahun_awal), int(tahun_akhir)])


def query_prakiraan(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    base_path: Optional[str | Path] = None,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    path_pred = _sumber_tabel(base_path, "agregat/prediksi_bulanan.parquet")
    path_metrik = _sumber_tabel(base_path, "agregat/metrik_model.parquet")
    where_sql, params = bangun_filter(pulau=pulau, provinsi=provinsi)
    sql_pred = f"""
        SELECT
            tahun,
            bulan,
            target_tahun,
            target_bulan,
            provinsi,
            pulau,
            kategori_aktual,
            prediksi_model,
            prediksi_baseline
        FROM read_parquet('{path_pred}')
        {where_sql}
        ORDER BY target_tahun, target_bulan, provinsi
    """
    sql_metrik = f"""
        SELECT model, macro_f1, akurasi, cm_json, n_latih, n_uji
        FROM read_parquet('{path_metrik}')
    """
    return _execute_to_polars(con, sql_pred, params), _execute_to_polars(con, sql_metrik)


def query_tabel_detail(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    sembunyikan_cakupan_rendah: bool = False,
    limit: int = 500,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_prov = _sumber_tabel(base_path, "agregat/bulanan_prov.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
        sembunyikan_cakupan_rendah=sembunyikan_cakupan_rendah,
    )
    params.append(int(limit))
    sql = f"""
        SELECT
            tahun,
            bulan,
            provinsi,
            pulau,
            ROUND(hujan_mm, 1) AS hujan_mm,
            ROUND(hari_hujan, 1) AS hari_hujan,
            periode_kering_maks,
            ROUND(neraca_air_mm, 1) AS neraca_air_mm,
            ROUND(tmean, 2) AS tmean,
            ROUND(z_hujan, 2) AS z_hujan,
            ROUND(pct_normal, 1) AS pct_normal,
            n_titik
        FROM read_parquet('{path_prov}')
        {where_sql}
        ORDER BY tahun DESC, bulan DESC, z_hujan ASC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params)


def query_hujan_ekstrem(
    con: duckdb.DuckDBPyConnection,
    pulau: Optional[Sequence[str]] = None,
    provinsi: Optional[Sequence[str]] = None,
    bulan_awal: Optional[tuple[int, int]] = None,
    bulan_akhir: Optional[tuple[int, int]] = None,
    musim: Optional[str] = None,
    limit: int = 500,
    base_path: Optional[str | Path] = None,
) -> pl.DataFrame:
    path_ekstrem = _sumber_tabel(base_path, "agregat/hujan_ekstrem.parquet")
    where_sql, params = bangun_filter(
        pulau=pulau,
        provinsi=provinsi,
        bulan_awal=bulan_awal,
        bulan_akhir=bulan_akhir,
        musim=musim,
    )
    params.append(int(limit))
    sql = f"""
        SELECT
            tanggal,
            grid_id,
            provinsi,
            pulau,
            ROUND(hujan_mm, 1) AS hujan_mm,
            ROUND(ambang_p99, 1) AS ambang_p99
        FROM read_parquet('{path_ekstrem}')
        {where_sql}
        ORDER BY hujan_mm DESC, tanggal DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, params)
