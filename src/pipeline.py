import math
import os
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import rasterio
from rasterio.windows import Window

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_DIR = Path(
    os.environ.get(
        "NUSA_DATA_RAW_DIR",
        str(PROJECT_ROOT / "data" / "raw"),
    )
).expanduser()

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "population_grid.parquet"
)

EXPECTED_YEARS = {2010, 2015, 2020}
EXPECTED_CRS = "EPSG:4326"

CELL_SIZE = 0.25
CHUNK_ROWS = 32

REQUIRED_COLUMNS = [
    "year",
    "grid_row",
    "grid_col",
    "longitude",
    "latitude",
    "population_sum",
    "pixel_count",
    "population_mean",
]


def extract_year(file_path):
    """Mengambil tahun dari nama file raster."""
    try:
        year = int(file_path.name.split("_")[3])
    except (IndexError, ValueError) as exc:
        raise ValueError(
            f"Nama file raster tidak sesuai format: {file_path.name}"
        ) from exc

    if year not in EXPECTED_YEARS:
        raise ValueError(f"Tahun raster tidak didukung: {year}")

    return year


def validate_raster(src, file_path):
    """Memvalidasi metadata raster sebelum pemrosesan."""

    if src.count != 1:
        raise ValueError(
            f"{file_path.name}: raster harus memiliki satu band."
        )

    if src.crs is None or not src.crs.equals(
        rasterio.crs.CRS.from_epsg(4326)
    ):
        raise ValueError(
            f"{file_path.name}: CRS harus WGS84 / EPSG:4326."
        )

    if src.width <= 0 or src.height <= 0:
        raise ValueError(
            f"{file_path.name}: dimensi raster tidak valid."
        )

    if src.dtypes[0] not in ("float32", "float64"):
        raise ValueError(
            f"{file_path.name}: tipe data harus Float32 atau Float64."
        )

    if src.transform.a <= 0 or src.transform.e >= 0:
        raise ValueError(
            f"{file_path.name}: orientasi atau resolusi raster tidak valid."
        )

    if not np.isclose(abs(src.transform.a), abs(src.transform.e)):
        raise ValueError(
            f"{file_path.name}: resolusi piksel tidak konsisten."
        )

    if not np.isfinite(src.transform.a) or not np.isfinite(src.transform.e):
        raise ValueError(
            f"{file_path.name}: transform raster tidak valid."
        )


def validate_population_table(table):
    """Memvalidasi kualitas dan keunikan data hasil agregasi."""

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in table.column_names
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom hasil pengolahan tidak lengkap: {missing_columns}"
        )

    if table.num_rows == 0:
        raise ValueError("Hasil pengolahan tidak memiliki data.")

    for column in REQUIRED_COLUMNS:
        null_count = table[column].null_count
        if null_count:
            raise ValueError(
                f"Kolom {column} memiliki {null_count} nilai kosong."
            )

    for column in [
        "longitude",
        "latitude",
        "population_sum",
        "population_mean",
    ]:
        finite = pc.all(pc.is_finite(table[column])).as_py()
        if not finite:
            raise ValueError(
                f"Kolom {column} memiliki nilai tidak finite."
            )

    if pc.any(pc.less(table["population_sum"], 0)).as_py():
        raise ValueError("Populasi tidak boleh bernilai negatif.")

    if pc.any(pc.less_equal(table["pixel_count"], 0)).as_py():
        raise ValueError("pixel_count harus lebih besar dari nol.")

    keys = list(
        zip(
            table["year"].to_pylist(),
            table["grid_row"].to_pylist(),
            table["grid_col"].to_pylist(),
        )
    )

    if len(keys) != len(set(keys)):
        raise ValueError(
            "Ditemukan kombinasi year, grid_row, grid_col duplikat."
        )

    return True


def process_raster(file_path):
    """Membaca raster bertahap dan mengagregasikan populasi."""

    year = extract_year(file_path)

    print(f"\nMemproses tahun {year}...")
    start = time.time()

    with rasterio.open(file_path) as src:
        validate_raster(src, file_path)

        height = src.height
        width = src.width

        pixel_width = abs(src.transform.a)
        pixel_height = abs(src.transform.e)

        n_cols = math.ceil(width * pixel_width / CELL_SIZE)
        n_rows = math.ceil(height * pixel_height / CELL_SIZE)
        n_bins = n_rows * n_cols

        population_sum = np.zeros(n_bins, dtype=np.float64)
        pixel_count = np.zeros(n_bins, dtype=np.int64)

        col_indices = np.arange(width)
        col_bins = np.floor(
            col_indices * pixel_width / CELL_SIZE
        ).astype(np.int32)

        total_chunks = math.ceil(height / CHUNK_ROWS)

        for chunk_number, row_start in enumerate(
            range(0, height, CHUNK_ROWS), start=1
        ):
            rows = min(CHUNK_ROWS, height - row_start)
            window = Window(0, row_start, width, rows)

            masked_data = src.read(
                1,
                window=window,
                masked=True,
            )

            values = np.asarray(masked_data.data)

            valid = (
                ~np.ma.getmaskarray(masked_data)
                & np.isfinite(values)
                & (values >= 0)
            )

            row_indices = np.arange(row_start, row_start + rows)
            row_bins = np.floor(
                row_indices * pixel_height / CELL_SIZE
            ).astype(np.int32)

            bin_ids = (
                row_bins[:, None] * n_cols
                + col_bins[None, :]
            )

            valid_ids = bin_ids[valid]
            valid_values = values[valid]

            population_sum += np.bincount(
                valid_ids,
                weights=valid_values,
                minlength=n_bins,
            )

            pixel_count += np.bincount(
                valid_ids,
                minlength=n_bins,
            )

            if chunk_number % 20 == 0 or chunk_number == total_chunks:
                print(
                    f"  Progres: {chunk_number}/{total_chunks} bagian"
                )

        occupied = np.flatnonzero(pixel_count > 0)

        if len(occupied) == 0:
            raise ValueError(
                f"{file_path.name}: tidak ditemukan piksel populasi valid."
            )

        grid_rows = occupied // n_cols
        grid_cols = occupied % n_cols

        left = src.bounds.left
        right = src.bounds.right
        top = src.bounds.top
        bottom = src.bounds.bottom

        longitude = left + (grid_cols + 0.5) * CELL_SIZE
        latitude = top - (grid_rows + 0.5) * CELL_SIZE

        longitude = np.clip(longitude, left, right)
        latitude = np.clip(latitude, bottom, top)

        sums = population_sum[occupied]
        counts = pixel_count[occupied]

        table = pa.table({
            "year": np.full(len(occupied), year, dtype=np.int16),
            "grid_row": grid_rows.astype(np.int32),
            "grid_col": grid_cols.astype(np.int32),
            "longitude": longitude.astype(np.float64),
            "latitude": latitude.astype(np.float64),
            "population_sum": sums,
            "pixel_count": counts,
            "population_mean": sums / counts,
        })

        validate_population_table(table)

        print("  Jumlah grid berisi data:", len(occupied))
        print("  Total estimasi populasi:", round(float(sums.sum()), 2))
        print("  Waktu proses:", round(time.time() - start, 2), "detik")

        return table


def find_source_files():
    """Memastikan semua raster untuk tahun yang dibutuhkan tersedia."""

    if not SOURCE_DIR.is_dir():
        raise FileNotFoundError(
            f"Folder data mentah tidak ditemukan: {SOURCE_DIR}\n"
            "Atur NUSA_DATA_RAW_DIR ke folder yang berisi file GeoTIFF."
        )

    files = sorted(
        SOURCE_DIR.glob("IDN_ppp_v2b_*_UNadj.tif")
    )

    year_to_file = {}

    for file_path in files:
        year = extract_year(file_path)

        if year in year_to_file:
            raise ValueError(
                f"Ditemukan lebih dari satu raster untuk tahun {year}."
            )

        year_to_file[year] = file_path

    missing_years = EXPECTED_YEARS - set(year_to_file)

    if missing_years:
        raise FileNotFoundError(
            f"Raster untuk tahun berikut belum tersedia: "
            f"{sorted(missing_years)}"
        )

    return [year_to_file[year] for year in sorted(EXPECTED_YEARS)]


def main():
    files = find_source_files()

    tables = [
        process_raster(file_path)
        for file_path in files
    ]

    combined = pa.concat_tables(tables)

    validate_population_table(combined)

    years = set(combined["year"].to_pylist())
    if years != EXPECTED_YEARS:
        raise ValueError(
            f"Tahun pada hasil akhir tidak sesuai: {sorted(years)}"
        )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    pq.write_table(
        combined,
        OUTPUT_FILE,
        compression="zstd",
    )

    print("\n" + "=" * 50)
    print("PIPELINE SELESAI")
    print("Validasi kualitas data: LULUS")
    print("Jumlah baris:", combined.num_rows)
    print("Kolom:", combined.column_names)
    print("File:", OUTPUT_FILE)
    print(
        "Ukuran file:",
        round(OUTPUT_FILE.stat().st_size / (1024 * 1024), 2),
        "MB",
    )


if __name__ == "__main__":
    main()
