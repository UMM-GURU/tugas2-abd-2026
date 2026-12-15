"""Pengujian fungsi analisis NUSA DATA."""

import polars as pl
import pytest

from src import queries as q


@pytest.fixture
def dataset_uji(tmp_path, monkeypatch):
    data = pl.DataFrame({
        "year": [2010, 2010, 2010, 2010,
                 2020, 2020, 2020, 2020, 2020],
        "grid_row": [1, 2, 3, 4, 1, 2, 3, 4, 5],
        "grid_col": [1, 2, 3, 4, 1, 2, 3, 4, 5],
        "longitude": [100.0, 101.0, 102.0, 103.0,
                      100.0, 101.0, 102.0, 103.0, 104.0],
        "latitude": [-5.0, -6.0, -7.0, -8.0,
                     -5.0, -6.0, -7.0, -8.0, -9.0],
        "population_sum": [1.0, 5.0, 20.0, 200.0,
                           2.0, 8.0, 50.0, 500.0, 10000.0],
        "pixel_count": [10, 10, 10, 10, 10, 10, 10, 10, 10],
        "population_mean": [0.1, 0.5, 2.0, 20.0,
                            0.2, 0.8, 5.0, 50.0, 1000.0],
    })

    file_parquet = tmp_path / "population_grid.parquet"
    data.write_parquet(file_parquet)

    monkeypatch.setattr(q, "DATA_FILE", file_parquet)


def test_ringkasan_tahunan(dataset_uji):
    hasil = q.query_ringkasan_tahunan()

    assert hasil.height == 2
    assert hasil["year"].to_list() == [2010, 2020]
    assert hasil["jumlah_grid"].to_list() == [4, 5]
    assert hasil["total_populasi"].to_list() == pytest.approx(
        [226.0, 10560.0]
    )


def test_kpi_tahun_2020(dataset_uji):
    hasil = q.query_kpi(2020)

    assert hasil["jumlah_grid"][0] == 5
    assert hasil["total_populasi"][0] == pytest.approx(10560.0)
    assert hasil["populasi_grid_tertinggi"][0] == pytest.approx(10000.0)


def test_query_grid(dataset_uji):
    hasil = q.query_grid(2020)

    assert hasil.height == 5
    assert hasil["year"].unique().to_list() == [2020]
    assert hasil["population_sum"].to_list() == sorted(
        hasil["population_sum"].to_list(), reverse=True
    )


def test_query_top_grid(dataset_uji):
    hasil = q.query_top_grid(2020, limit=2)

    assert hasil.height == 2
    assert hasil["population_sum"].to_list() == [10000.0, 500.0]


def test_distribusi_populasi(dataset_uji):
    hasil = q.query_distribusi(2020)

    assert hasil["jumlah_grid"].sum() == 5
    assert hasil["kategori"].to_list() == [
        "1 - 10", "10 - 100", ">= 100"
    ]


def test_moving_average(dataset_uji):
    ringkasan = q.query_ringkasan_tahunan()
    hasil = q.hitung_moving_average_polars(ringkasan, window_size=2)

    assert hasil.height == 2
    assert hasil["moving_average"][0] is None
    assert hasil["moving_average"][1] == pytest.approx(5393.0)


def test_deteksi_anomali_iqr():
    data = pl.DataFrame({
        "population_sum": [1.0, 2.0, 3.0, 4.0, 100.0]
    })

    hasil = q.deteksi_anomali_iqr_polars(data)

    assert hasil["population_sum"].to_list() == [100.0]


def test_deteksi_anomali_data_kosong():
    data = pl.DataFrame({
        "population_sum": []
    })

    hasil = q.deteksi_anomali_iqr_polars(data)

    assert hasil.is_empty()
