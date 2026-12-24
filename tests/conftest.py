from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

from src.pipeline import jalankan_pipeline


def buat_sumber_sintetis(
    base_dir: Path,
    tahun_list: list[int],
    sisip_anomali_tmax: bool = True,
) -> None:
    sumber_dir = base_dir / "sumber"
    ref_dir = sumber_dir / "referensi"
    ext_dir = base_dir / "external"
    sumber_dir.mkdir(parents=True, exist_ok=True)
    ref_dir.mkdir(parents=True, exist_ok=True)
    ext_dir.mkdir(parents=True, exist_ok=True)

    ref_df = pl.DataFrame(
        {
            "grid_id": ["G1", "G2", "G3"],
            "latitude": [-6.5, -7.0, -5.8],
            "longitude": [106.5, 110.4, 134.2],
            "province": ["Jawa Barat", "Jawa Tengah", "Maluku"],
            "island_group": ["Jawa", "Jawa", "Papua"],
            "elevation_m": [100.0, 50.0, 10.0],
        }
    )
    ref_df.write_csv(ref_dir / "grid_points_enriched.csv")

    iklim_rows = []
    for yr in range(2016, 2026):
        for bln in range(1, 13):
            iklim_rows.append({"tahun": yr, "bulan": bln, "oni": 0.1, "dmi": 0.1})
    pl.DataFrame(iklim_rows).write_csv(ext_dir / "indeks_iklim.csv")

    for yr in tahun_list:
        d = date(yr, 1, 1)
        end = date(yr, 12, 31)
        rows = []
        idx = 0
        while d <= end:
            for gid in ["G1", "G2", "G3"]:
                hujan = 0.0 if (idx % 5 != 0) else 12.0
                tmean = 27.0
                tmax = 31.0
                if sisip_anomali_tmax and gid == "G1" and d == date(yr, 4, 10):
                    tmax = 47.5
                rows.append(
                    {
                        "grid_id": gid,
                        "latitude": -6.5,
                        "longitude": 106.5,
                        "date": d,
                        "temperature_2m_mean": tmean,
                        "temperature_2m_max": tmax,
                        "temperature_2m_min": 23.0,
                        "precipitation_sum": hujan,
                        "relative_humidity_2m_mean": 80,
                        "et0_fao_evapotranspiration": 4.0,
                    }
                )
            d += timedelta(days=1)
            idx += 1
        pl.DataFrame(rows).with_columns(
            pl.col("date").cast(pl.Datetime("ns"))
        ).write_parquet(sumber_dir / f"agroclimate_{yr}.parquet")


@pytest.fixture
def sumber_factory():
    return buat_sumber_sintetis


@pytest.fixture
def data_lokal(tmp_path):
    buat_sumber_sintetis(tmp_path, [2016, 2017])
    jalankan_pipeline(tmp_path, mulai=2016, sampai=2017)
    return tmp_path

