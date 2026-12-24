from pathlib import Path

import polars as pl
import pytest

from src.agregat import bangun_indeks_iklim


def test_total_hujan_agregat_sama_dengan_bersih(data_lokal):
    df_bersih = pl.read_parquet(data_lokal / "bersih" / "*" / "*.parquet")
    total_bersih = df_bersih["hujan_mm"].sum()

    df_grid = pl.read_parquet(data_lokal / "agregat" / "bulanan_grid.parquet")
    assert df_grid["hujan_mm"].sum() == pytest.approx(total_bersih, rel=1e-6)

    df_prov = pl.read_parquet(data_lokal / "agregat" / "bulanan_prov.parquet")
    total_dari_prov = (df_prov["hujan_mm"] * df_prov["n_titik"]).sum()
    assert total_dari_prov == pytest.approx(total_bersih, rel=1e-6)

    df_ref = pl.read_parquet(data_lokal / "agregat" / "ref_wilayah.parquet")
    maluku = df_ref.filter(pl.col("provinsi") == "Maluku")["pulau"].to_list()
    assert maluku == ["Maluku"]


def test_indeks_iklim_lengkap_dan_wajar(tmp_path):
    csv_path = Path("data/external/indeks_iklim.csv")
    assert csv_path.exists(), "data/external/indeks_iklim.csv wajib ada di repo"

    df = bangun_indeks_iklim(csv_path, tmp_path / "indeks_iklim.parquet")
    assert df.height == 120
    assert df["oni"].min() >= -3.0 and df["oni"].max() <= 3.0
    assert df["dmi"].min() >= -3.0 and df["dmi"].max() <= 3.0

    okt_2019 = df.filter((pl.col("tahun") == 2019) & (pl.col("bulan") == 10))
    assert okt_2019["fase_iod"].item() == "IOD positif"

    okt_2023 = df.filter((pl.col("tahun") == 2023) & (pl.col("bulan") == 10))
    assert okt_2023["fase_enso"].item() == "El Niño"
    assert okt_2023["fase_iod"].item() == "IOD positif"

