"""Pembungkus kompatibilitas yang meneruskan pemanggilan ke `src.queries`.

Seluruh logika koneksi DuckDB (`hf://`), kueri SQL berparameter (`?`), dan
klasifikasi isu kini terpusat di `src/queries.py` sesuai struktur Tugas 2.
"""
from __future__ import annotations

from src.queries import (
    DEFAULT_PARQUET,
    HF_FILENAME,
    HF_PARQUET_URL,
    HF_REPO_ID,
    KATA_KUNCI_ISU,
    TANGGAL_MAX,
    TANGGAL_MIN,
    ambil_daftar_isu,
    ambil_daftar_portal,
    ambil_daftar_wilayah,
    ambil_rentang_tanggal,
    ambil_ringkasan_dashboard,
    bangun_filter_sql,
    buat_koneksi,
    daftar_isu,
    klasifikasi_isu,
    sumber_parquet,
)

__all__ = [
    "DEFAULT_PARQUET",
    "HF_FILENAME",
    "HF_PARQUET_URL",
    "HF_REPO_ID",
    "KATA_KUNCI_ISU",
    "TANGGAL_MAX",
    "TANGGAL_MIN",
    "ambil_daftar_isu",
    "ambil_daftar_portal",
    "ambil_daftar_wilayah",
    "ambil_rentang_tanggal",
    "ambil_ringkasan_dashboard",
    "bangun_filter_sql",
    "buat_koneksi",
    "daftar_isu",
    "klasifikasi_isu",
    "sumber_parquet",
]
