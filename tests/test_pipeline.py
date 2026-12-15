import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from src import pipeline


def create_raster(path, data, crs="EPSG:4326"):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=data.shape[0],
        width=data.shape[1],
        count=1,
        dtype="float32",
        crs=crs,
        transform=from_origin(100, -5, 0.1, 0.1),
        nodata=-9999,
    ) as dst:
        dst.write(data.astype("float32"), 1)


def test_process_raster_aggregates_population(tmp_path, monkeypatch):
    data = np.array(
        [
            [1, 2, 3, 4],
            [5, -9999, 7, 8],
            [9, 10, np.nan, 12],
            [13, 14, 15, 16],
        ],
        dtype=np.float32,
    )

    raster_path = tmp_path / "IDN_ppp_v2b_2010_UNadj.tif"
    create_raster(raster_path, data)

    monkeypatch.setattr(pipeline, "CHUNK_ROWS", 2)

    table = pipeline.process_raster(raster_path)

    assert table.num_rows == 4
    assert set(table["year"].to_pylist()) == {2010}

    rows = {
        (row["grid_row"], row["grid_col"]): row
        for row in table.to_pylist()
    }

    assert rows[(0, 0)]["population_sum"] == pytest.approx(37)
    assert rows[(0, 0)]["pixel_count"] == 7

    assert rows[(0, 1)]["population_sum"] == pytest.approx(24)
    assert rows[(0, 1)]["pixel_count"] == 3

    assert rows[(1, 0)]["population_sum"] == pytest.approx(42)
    assert rows[(1, 0)]["pixel_count"] == 3

    assert rows[(1, 1)]["population_sum"] == pytest.approx(16)
    assert rows[(1, 1)]["pixel_count"] == 1


def test_process_raster_rejects_invalid_crs(tmp_path):
    data = np.ones((4, 4), dtype=np.float32)
    raster_path = tmp_path / "IDN_ppp_v2b_2010_UNadj.tif"

    create_raster(raster_path, data, crs="EPSG:3857")

    with pytest.raises(ValueError, match="CRS harus WGS84"):
        pipeline.process_raster(raster_path)


def test_process_raster_rejects_empty_population(tmp_path):
    data = np.full((4, 4), -9999, dtype=np.float32)
    raster_path = tmp_path / "IDN_ppp_v2b_2010_UNadj.tif"

    create_raster(raster_path, data)

    with pytest.raises(ValueError, match="tidak ditemukan piksel"):
        pipeline.process_raster(raster_path)


def test_extract_year_rejects_unsupported_year():
    path = pipeline.Path("IDN_ppp_v2b_2025_UNadj.tif")

    with pytest.raises(ValueError, match="tidak didukung"):
        pipeline.extract_year(path)


def test_validate_population_table_rejects_negative_population():
    import pyarrow as pa

    table = pa.table(
        {
            "year": [2010],
            "grid_row": [0],
            "grid_col": [0],
            "longitude": [100.0],
            "latitude": [-5.0],
            "population_sum": [-10.0],
            "pixel_count": [1],
            "population_mean": [-10.0],
        }
    )

    with pytest.raises(ValueError, match="tidak boleh bernilai negatif"):
        pipeline.validate_population_table(table)
