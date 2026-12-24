import argparse
import calendar
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import polars as pl

KOLOM_WAJIB = [
    "grid_id",
    "latitude",
    "longitude",
    "date",
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "relative_humidity_2m_mean",
    "et0_fao_evapotranspiration",
]

KOREKSI_PULAU_PROVINSI = {
    "Maluku": "Maluku",
    "Maluku Utara": "Maluku",
    "Papua": "Papua",
    "Papua Barat": "Papua",
    "Papua Barat Daya": "Papua",
    "Papua Pegunungan": "Papua",
    "Papua Selatan": "Papua",
    "Papua Tengah": "Papua",
}


class SchemaError(Exception):
    pass


class QualityGateError(Exception):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_replace(tmp_path: Path, target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp_path, target_path)


def unduh_sumber(data_dir: Path, repo_id: str) -> None:
    from huggingface_hub import snapshot_download

    snapshot_download(
        repo_id=repo_id,
        repo_type="dataset",
        allow_patterns=["sumber/**"],
        local_dir=str(data_dir),
    )


def validasi_skema(sumber_file: Path) -> None:
    lf = pl.scan_parquet(sumber_file)
    kolom_ada = set(lf.collect_schema().names())
    hilang = [k for k in KOLOM_WAJIB if k not in kolom_ada]
    if hilang:
        raise SchemaError(
            f"Skema {sumber_file.name} berubah, kolom wajib hilang: {hilang}"
        )


def bangun_ref_wilayah(csv_path: Path, output_parquet: Path) -> pl.DataFrame:
    df = pl.read_csv(csv_path)
    kolom_pulau = (
        pl.when(pl.col("province").is_in(list(KOREKSI_PULAU_PROVINSI.keys())))
        .then(pl.col("province").replace_strict(KOREKSI_PULAU_PROVINSI, default=pl.col("island_group")))
        .otherwise(pl.col("island_group"))
        .alias("pulau")
    )
    df_ref = (
        df.with_columns(
            pl.col("province").alias("provinsi"),
            kolom_pulau,
            pl.col("elevation_m").cast(pl.Float64).alias("elevasi_m"),
        )
        .with_columns(
            pl.len().over("provinsi").cast(pl.Int32).alias("n_titik_prov")
        )
        .with_columns(
            (pl.col("n_titik_prov") < 5).alias("cakupan_rendah")
        )
        .select([
            "grid_id",
            "latitude",
            "longitude",
            "provinsi",
            "pulau",
            "elevasi_m",
            "n_titik_prov",
            "cakupan_rendah",
        ])
    )
    tmp_path = output_parquet.with_suffix(".parquet.tmp")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    df_ref.write_parquet(tmp_path)
    _atomic_replace(tmp_path, output_parquet)
    return df_ref


def extract_load_raw(sumber_file: Path, raw_dir: Path, tahun: int) -> Path:
    validasi_skema(sumber_file)
    dimuat_pada = datetime.now(timezone.utc).replace(tzinfo=None)
    target = raw_dir / f"tahun={tahun}" / "part-0.parquet"
    tmp = target.with_suffix(".parquet.tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    (
        pl.scan_parquet(sumber_file)
        .with_columns(
            pl.lit(sumber_file.name).alias("_file_sumber"),
            pl.lit(dimuat_pada).alias("_dimuat_pada"),
        )
        .sink_parquet(tmp)
    )
    _atomic_replace(tmp, target)
    return target


def transform_tahun(
    con: duckdb.DuckDBPyConnection,
    raw_dir: Path,
    ref_parquet: Path,
    bersih_dir: Path,
    ditolak_dir: Path,
    tahun: int,
    maks_ditolak: float = 0.01,
    cek_lengkap: bool = True,
) -> dict:
    t0 = time.perf_counter()
    raw_curr = raw_dir / f"tahun={tahun}" / "part-0.parquet"
    if not raw_curr.exists():
        raise FileNotFoundError(f"Partisi raw tidak ditemukan: {raw_curr}")

    raw_prev = raw_dir / f"tahun={tahun - 1}" / "part-0.parquet"
    if raw_prev.exists():
        sumber_sql = f"""
            SELECT * FROM read_parquet('{raw_prev.as_posix()}')
            UNION ALL
            SELECT * FROM read_parquet('{raw_curr.as_posix()}')
        """
    else:
        sumber_sql = f"SELECT * FROM read_parquet('{raw_curr.as_posix()}')"

    con.execute("DROP TABLE IF EXISTS _tmp_transform")
    con.execute(f"""
        CREATE TEMP TABLE _tmp_transform AS
        WITH dasar AS (
            SELECT
                s.grid_id,
                CAST(s.date AS DATE) AS tanggal,
                CAST(YEAR(CAST(s.date AS DATE)) AS SMALLINT) AS tahun,
                CAST(MONTH(CAST(s.date AS DATE)) AS SMALLINT) AS bulan,
                r.provinsi,
                r.pulau,
                TRY_CAST(s.precipitation_sum AS DOUBLE) AS hujan_mm,
                TRY_CAST(s.et0_fao_evapotranspiration AS DOUBLE) AS et0_mm,
                TRY_CAST(s.temperature_2m_mean AS DOUBLE) AS tmean,
                TRY_CAST(s.temperature_2m_min AS DOUBLE) AS tmin,
                TRY_CAST(s.temperature_2m_max AS DOUBLE) AS tmax_raw,
                TRY_CAST(s.relative_humidity_2m_mean AS SMALLINT) AS rh_mean,
                s._file_sumber,
                s._dimuat_pada
            FROM ({sumber_sql}) s
            LEFT JOIN read_parquet('{ref_parquet.as_posix()}') r
                ON s.grid_id = r.grid_id
        ),
        bersihkan AS (
            SELECT
                *,
                CASE
                    WHEN tmax_raw IS NOT NULL AND tmean IS NOT NULL AND (tmax_raw - tmean) > 12.0
                    THEN 'tmax - tmean > 12 C'
                    ELSE NULL
                END AS _alasan_tmax,
                CASE
                    WHEN tmax_raw IS NOT NULL AND tmean IS NOT NULL AND (tmax_raw - tmean) > 12.0
                    THEN NULL
                    ELSE tmax_raw
                END AS tmax,
                CASE WHEN hujan_mm < 1.0 THEN 1 ELSE 0 END AS _is_kering,
                SUM(CASE WHEN hujan_mm >= 1.0 THEN 1 ELSE 0 END) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                ) AS _wet_grp
            FROM dasar
        ),
        indikator AS (
            SELECT
                grid_id,
                tanggal,
                tahun,
                bulan,
                provinsi,
                pulau,
                hujan_mm,
                et0_mm,
                tmean,
                tmin,
                tmax,
                tmax_raw,
                _alasan_tmax,
                rh_mean,
                SUM(hujan_mm) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
                ) AS hujan_7d,
                SUM(hujan_mm) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                ) AS hujan_30d,
                CASE
                    WHEN tanggal < DATE '2016-03-30' THEN NULL
                    ELSE SUM(hujan_mm) OVER (
                        PARTITION BY grid_id ORDER BY tanggal
                        ROWS BETWEEN 89 PRECEDING AND CURRENT ROW
                    )
                END AS hujan_90d,
                CAST(SUM(CASE WHEN hujan_mm >= 1.0 THEN 1 ELSE 0 END) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                ) AS DOUBLE) AS hari_hujan_30d,
                MAX(hujan_mm) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                ) AS hujan_maks_30d,
                CASE
                    WHEN _is_kering = 1 THEN CAST(SUM(_is_kering) OVER (
                        PARTITION BY grid_id, _wet_grp ORDER BY tanggal
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) AS INTEGER)
                    ELSE 0
                END AS periode_kering_hari,
                (hujan_mm - et0_mm) AS neraca_air_mm,
                SUM(hujan_mm - et0_mm) OVER (
                    PARTITION BY grid_id ORDER BY tanggal
                    ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                ) AS neraca_air_30d,
                (tanggal < DATE '2016-03-30') AS flag_warmup,
                _file_sumber,
                _dimuat_pada
            FROM bersihkan
        )
        SELECT * FROM indikator
        WHERE tahun = {tahun}
        ORDER BY grid_id, tanggal
    """)

    n_sumber = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{raw_curr.as_posix()}')"
    ).fetchone()[0]
    n_bersih, n_grid = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT grid_id) FROM _tmp_transform"
    ).fetchone()
    n_ditolak = con.execute(
        "SELECT COUNT(*) FROM _tmp_transform WHERE _alasan_tmax IS NOT NULL"
    ).fetchone()[0]

    if n_bersih == 0:
        raise QualityGateError(f"Tahun {tahun} tidak menghasilkan baris bersih.")
    if (n_ditolak / n_bersih) > maks_ditolak:
        raise QualityGateError(
            f"Quality gate gagal untuk {tahun}: ditolak {n_ditolak}/{n_bersih} "
            f"melebihi batas {maks_ditolak:.2%}"
        )
    if cek_lengkap and n_grid == 612:
        hari_tahun = 366 if calendar.isleap(tahun) else 365
        harapan = 612 * hari_tahun
        if n_bersih != harapan:
            raise QualityGateError(
                f"Quality gate gagal untuk {tahun}: baris {n_bersih} != {harapan}"
            )

    bersih_target = bersih_dir / f"tahun={tahun}" / "part-0.parquet"
    bersih_tmp = bersih_target.with_suffix(".parquet.tmp")
    bersih_tmp.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (
            SELECT
                grid_id, tanggal, tahun, bulan, provinsi, pulau,
                hujan_mm, et0_mm, tmean, tmin, tmax, rh_mean,
                hujan_7d, hujan_30d, hujan_90d, hari_hujan_30d,
                hujan_maks_30d, periode_kering_hari,
                neraca_air_mm, neraca_air_30d, flag_warmup,
                _file_sumber, _dimuat_pada
            FROM _tmp_transform
            ORDER BY grid_id, tanggal
        ) TO '{bersih_tmp.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    _atomic_replace(bersih_tmp, bersih_target)

    ditolak_target = ditolak_dir / f"tahun={tahun}" / "part-0.parquet"
    ditolak_tmp = ditolak_target.with_suffix(".parquet.tmp")
    ditolak_tmp.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (
            SELECT
                grid_id,
                tanggal,
                'tmax' AS kolom,
                tmax_raw AS nilai_asli,
                _alasan_tmax AS alasan
            FROM _tmp_transform
            WHERE _alasan_tmax IS NOT NULL
            ORDER BY grid_id, tanggal
        ) TO '{ditolak_tmp.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    _atomic_replace(ditolak_tmp, ditolak_target)
    con.execute("DROP TABLE IF EXISTS _tmp_transform")

    durasi = time.perf_counter() - t0
    return {
        "tahun": tahun,
        "sumber": n_sumber,
        "ditolak": n_ditolak,
        "bersih": n_bersih,
        "durasi": durasi,
    }


def _muat_manifest(manifest_path: Path) -> dict:
    if manifest_path.exists():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {}


def _simpan_manifest(manifest_path: Path, manifest: dict) -> None:
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    _atomic_replace(tmp, manifest_path)


def jalankan_pipeline(
    data_dir: Path,
    mulai: int = 2016,
    sampai: int = 2025,
    paksa: bool = False,
    maks_ditolak: float = 0.01,
) -> list[dict]:
    from src.agregat import bangun_semua_agregat

    sumber_dir = data_dir / "sumber"
    raw_dir = data_dir / "raw"
    bersih_dir = data_dir / "bersih"
    ditolak_dir = data_dir / "ditolak"
    agregat_dir = data_dir / "agregat"
    external_csv = data_dir / "external" / "indeks_iklim.csv"
    manifest_path = data_dir / "manifest.json"

    ref_csv = sumber_dir / "referensi" / "grid_points_enriched.csv"
    ref_parquet = agregat_dir / "ref_wilayah.parquet"
    bangun_ref_wilayah(ref_csv, ref_parquet)

    manifest = _muat_manifest(manifest_path)
    tahun_berubah = set()
    for tahun in range(mulai, sampai + 1):
        sumber_file = sumber_dir / f"agroclimate_{tahun}.parquet"
        if not sumber_file.exists():
            continue
        digest = _sha256(sumber_file)
        if paksa or manifest.get(str(tahun)) != digest:
            extract_load_raw(sumber_file, raw_dir, tahun)
            manifest[str(tahun)] = digest
            tahun_berubah.add(tahun)
            if tahun + 1 <= sampai:
                tahun_berubah.add(tahun + 1)

    hasil = []
    con = duckdb.connect()
    try:
        for tahun in sorted(tahun_berubah):
            if not (raw_dir / f"tahun={tahun}" / "part-0.parquet").exists():
                continue
            info = transform_tahun(
                con=con,
                raw_dir=raw_dir,
                ref_parquet=ref_parquet,
                bersih_dir=bersih_dir,
                ditolak_dir=ditolak_dir,
                tahun=tahun,
                maks_ditolak=maks_ditolak,
            )
            hasil.append(info)
            print(
                f"{info['tahun']} | sumber {info['sumber']} | "
                f"ditolak {info['ditolak']} | bersih {info['bersih']} | "
                f"{info['durasi']:.2f} s"
            )
        if hasil or paksa:
            bangun_semua_agregat(
                con=con,
                bersih_dir=bersih_dir,
                ref_parquet=ref_parquet,
                indeks_csv=external_csv,
                agregat_dir=agregat_dir,
            )
    finally:
        con.close()

    _simpan_manifest(manifest_path, manifest)
    return hasil


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline ELT Agroklimat Indonesia")
    parser.add_argument("--unduh", action="store_true", help="Unduh sumber dari HuggingFace Datasets")
    parser.add_argument("--paksa", action="store_true", help="Proses ulang semua tahun")
    parser.add_argument("--mulai", type=int, default=2016, help="Tahun awal")
    parser.add_argument("--sampai", type=int, default=2025, help="Tahun akhir")
    args = parser.parse_args()

    data_dir = Path(os.environ.get("PIPELINE_DATA_DIR", "data"))
    maks_ditolak = float(os.environ.get("PIPELINE_MAKS_DITOLAK", "0.01"))
    repo_id = os.environ.get("HF_DATASET_REPO", "theworldisugly/agroklimat-indonesia")

    try:
        if args.unduh:
            unduh_sumber(data_dir, repo_id)
        jalankan_pipeline(
            data_dir=data_dir,
            mulai=args.mulai,
            sampai=args.sampai,
            paksa=args.paksa,
            maks_ditolak=maks_ditolak,
        )
        return 0
    except SchemaError as e:
        print(f"ERROR SKEMA: {e}", file=sys.stderr)
        return 2
    except QualityGateError as e:
        print(f"ERROR KUALITAS: {e}", file=sys.stderr)
        return 3
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
