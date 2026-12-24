from pathlib import Path

import duckdb
import polars as pl
import pytest

from src.pipeline import (
    QualityGateError,
    SchemaError,
    bangun_ref_wilayah,
    extract_load_raw,
    jalankan_pipeline,
    transform_tahun,
    validasi_skema,
)


def test_kontrak_data_bersih_dan_karantina_tmax(tmp_path, sumber_factory):
    sumber_factory(tmp_path, [2016, 2017])
    jalankan_pipeline(tmp_path, mulai=2016, sampai=2017)

    df_bersih = pl.read_parquet(tmp_path / "bersih" / "*" / "*.parquet")
    assert df_bersih.unique(subset=["grid_id", "tanggal"]).height == df_bersih.height

    per_hari = df_bersih.group_by("tanggal").len()
    assert per_hari["len"].unique().to_list() == [3]

    pelanggaran = df_bersih.filter(
        pl.col("tmax").is_not_null() & ((pl.col("tmax") - pl.col("tmean")) > 12.0)
    )
    assert pelanggaran.height == 0

    df_ditolak = pl.read_parquet(tmp_path / "ditolak" / "*" / "*.parquet")
    assert df_ditolak.height == 2
    assert set(df_ditolak["kolom"].to_list()) == {"tmax"}


def test_skema_sumber_berubah_error_jelas(tmp_path):
    bad_file = tmp_path / "agroclimate_2016.parquet"
    pl.DataFrame({"grid_id": ["G1"], "precipitation_sum": [1.0]}).write_parquet(bad_file)

    with pytest.raises(SchemaError, match="kolom wajib hilang"):
        validasi_skema(bad_file)


def test_idempoten_dan_inkremental(tmp_path, sumber_factory):
    sumber_factory(tmp_path, [2016, 2017])
    h1 = jalankan_pipeline(tmp_path, mulai=2016, sampai=2017)
    assert len(h1) == 2

    h2 = jalankan_pipeline(tmp_path, mulai=2016, sampai=2017)
    assert len(h2) == 0

    h3 = jalankan_pipeline(tmp_path, mulai=2016, sampai=2017, paksa=True)
    assert len(h3) == 2


def test_quality_gate_gagal_jika_ditolak_melebihi_batas(tmp_path, sumber_factory):
    sumber_factory(tmp_path, [2016], sisip_anomali_tmax=True)
    ref_parquet = tmp_path / "agregat" / "ref_wilayah.parquet"
    bangun_ref_wilayah(tmp_path / "sumber" / "referensi" / "grid_points_enriched.csv", ref_parquet)
    extract_load_raw(tmp_path / "sumber" / "agroclimate_2016.parquet", tmp_path / "raw", 2016)

    con = duckdb.connect()
    try:
        with pytest.raises(QualityGateError, match="Quality gate gagal"):
            transform_tahun(
                con=con,
                raw_dir=tmp_path / "raw",
                ref_parquet=ref_parquet,
                bersih_dir=tmp_path / "bersih",
                ditolak_dir=tmp_path / "ditolak",
                tahun=2016,
                maks_ditolak=0.0001,
                cek_lengkap=False,
            )
    finally:
        con.close()


def test_indikator_2017_cocok_dengan_resmi():
    pembanding = Path("data/sumber/referensi/agroclimate_with_indicators.parquet")
    bersih_2017 = Path("data/bersih/tahun=2017/part-0.parquet")
    if not pembanding.exists() or not bersih_2017.exists():
        pytest.skip("Dataset resmi lokal belum tersedia")

    con = duckdb.connect()
    try:
        diff = con.execute(
            f"""
            SELECT COUNT(*)
            FROM read_parquet('{bersih_2017.as_posix()}') b
            JOIN read_parquet('{pembanding.as_posix()}') r
              ON b.grid_id = r.grid_id AND b.tanggal = CAST(r.date AS DATE)
            WHERE ABS(b.hujan_7d - r.rainfall_7d) > 1e-4
               OR ABS(b.hujan_90d - r.rainfall_90d) > 1e-4
            """
        ).fetchone()[0]
        assert diff == 0
    finally:
        con.close()

