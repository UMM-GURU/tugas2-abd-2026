"""Persiapan pytest: dataset tiruan kecil dengan skema yang sama dengan dataset asli.

Dataset asli (1,66 juta baris) tidak ada di GitHub Actions karena di-ignore, jadi tes
memakai data tiruan: 4 kota (WIB, WITA, WIT), per jam, 1 Jan 2024 – 31 Des 2025 UTC.
Seperti data asli, beberapa jam terakhir 31 Des 2025 UTC jatuh ke 1 Jan 2026 waktu lokal,
sehingga pembatasan data ke 2021–2025 di src/queries.py ikut teruji.

File ini dijalankan pytest sebelum file tes mana pun, sehingga environment variable
CUACA_PARQUET sudah diisi sebelum src.utils membaca lokasi dataset.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import duckdb
import pytest

FOLDER_SEMENTARA = Path(tempfile.mkdtemp(prefix="cuaca_tes_"))
FILE_TIRUAN = FOLDER_SEMENTARA / "cuaca_tiruan.parquet"

SQL_DATA_TIRUAN = """
COPY (
    WITH lokasi(kode_provinsi, provinsi, kota, wilayah, zona_waktu, selisih_jam, lat, lon, suhu_dasar) AS (
        VALUES
            ('DKI',    'DKI Jakarta',      'Jakarta',  'Jawa',     'WIB',  7, -6.2, 106.8, 27.5),
            ('JABAR',  'Jawa Barat',       'Bandung',  'Jawa',     'WIB',  7, -6.9, 107.6, 23.0),
            ('SULSEL', 'Sulawesi Selatan', 'Makassar', 'Sulawesi', 'WITA', 8, -5.1, 119.4, 27.0),
            ('PAPUA',  'Papua',            'Jayapura', 'Papua',    'WIT',  9, -2.5, 140.7, 26.5)
    ),
    jam_utc AS (
        SELECT range AS waktu_utc
        FROM range(TIMESTAMP '2024-01-01 00:00:00', TIMESTAMP '2026-01-01 00:00:00', INTERVAL 1 HOUR)
    ),
    dasar AS (
        SELECT
            j.waktu_utc,
            j.waktu_utc + to_hours(l.selisih_jam) AS waktu_lokal,
            l.*,
            hash(l.kota || CAST(j.waktu_utc AS VARCHAR)) AS acak
        FROM jam_utc j
        CROSS JOIN lokasi l
    ),
    cuaca AS (
        SELECT
            *,
            ROUND(suhu_dasar + 4 * sin(2 * pi() * (hour(waktu_lokal) - 9) / 24) + (acak % 100) / 100.0, 1)
                AS suhu_c,
            CASE WHEN acak % 10 < 3 THEN ROUND(((acak // 10) % 300) / 10.0, 1) ELSE 0.0 END AS curah_hujan_mm,
            CAST((acak // 1000) % 101 AS SMALLINT) AS tutupan_awan_pct
        FROM dasar
    )
    SELECT
        waktu_utc,
        waktu_lokal,
        CAST(year(waktu_lokal) AS SMALLINT)  AS tahun,
        CAST(month(waktu_lokal) AS TINYINT)  AS bulan,
        CAST(hour(waktu_lokal) AS TINYINT)   AS jam,
        kode_provinsi,
        provinsi,
        kota,
        wilayah,
        zona_waktu,
        CAST(lat AS DOUBLE) AS lat,
        CAST(lon AS DOUBLE) AS lon,
        suhu_c,
        ROUND(suhu_c + 2.5, 1) AS suhu_terasa_c,
        CAST(60 + (acak // 100000) % 40 AS SMALLINT) AS kelembapan_pct,
        curah_hujan_mm,
        tutupan_awan_pct,
        ROUND(1005 + (acak % 80) / 10.0, 1) AS tekanan_hpa,
        ROUND(((acak // 7) % 200) / 10.0, 1) AS kecepatan_angin_kmh,
        ROUND(((acak // 7) % 200) / 10.0 + 5, 1) AS hembusan_angin_kmh,
        CAST(
            CASE
                WHEN curah_hujan_mm >= 10 THEN 65
                WHEN curah_hujan_mm >= 2.5 THEN 63
                WHEN curah_hujan_mm > 0 THEN 61
                WHEN tutupan_awan_pct >= 50 THEN 3
                ELSE 0
            END AS SMALLINT
        ) AS kode_cuaca,
        CASE
            WHEN curah_hujan_mm >= 10 THEN 'Hujan Lebat'
            WHEN curah_hujan_mm >= 2.5 THEN 'Hujan Sedang'
            WHEN curah_hujan_mm > 0 THEN 'Hujan Ringan'
            WHEN tutupan_awan_pct >= 50 THEN 'Berawan'
            ELSE 'Cerah'
        END AS kategori_cuaca
    FROM cuaca
    ORDER BY waktu_utc, kota
) TO '{path}' (FORMAT PARQUET)
"""


def _buat_data_tiruan() -> None:
    con = duckdb.connect()
    try:
        con.execute(SQL_DATA_TIRUAN.format(path=FILE_TIRUAN.as_posix()))
    finally:
        con.close()


# Harus terjadi sebelum src.utils di-import oleh file tes.
_buat_data_tiruan()
os.environ["CUACA_PARQUET"] = str(FILE_TIRUAN)

from src import queries  # noqa: E402

# Pastikan tes selalu membaca file tiruan, bukan folder data/partisi di laptop.
queries.PARTISI_PATH = FOLDER_SEMENTARA / "tidak_ada"


@pytest.fixture(scope="session")
def file_tiruan() -> Path:
    return FILE_TIRUAN


@pytest.fixture(scope="session")
def con_mentah():
    """Koneksi DuckDB terpisah ke file tiruan, untuk menghitung jawaban yang diharapkan."""
    con = duckdb.connect()
    con.execute(f"CREATE VIEW mentah AS SELECT * FROM read_parquet('{FILE_TIRUAN.as_posix()}')")
    yield con
    con.close()