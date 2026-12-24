"""Tes fungsi bantu di src/utils.py (tidak butuh dataset)."""

from __future__ import annotations

import math

import pytest

from src.utils import (
    VARIABEL,
    format_angka,
    format_delta,
    format_nilai,
    format_persen,
    info_variabel,
    unduh_dataset,
)


def test_format_angka_gaya_indonesia():
    assert format_angka(1665312) == "1.665.312"
    assert format_angka(27.35, 1) == "27,4"
    assert format_angka(None) == "-"
    assert format_angka(math.nan) == "-"


def test_format_nilai_dan_persen():
    assert format_nilai(27.354, "°C") == "27,4 °C"
    assert format_nilai(85, "%", 0) == "85%"
    assert format_persen(23.456) == "23,5%"
    assert format_nilai(None, "mm") == "-"


def test_format_delta():
    assert format_delta(0.23, "°C") == "+0,2 °C"
    assert format_delta(-1.5, "°C") == "-1,5 °C"
    assert format_delta(None) is None


def test_info_variabel():
    assert info_variabel("suhu")["kolom"] == "suhu_c"
    assert info_variabel("curah_hujan")["agregasi"] == "total"
    with pytest.raises(ValueError):
        info_variabel("tidak_ada")


def test_semua_variabel_lengkap():
    for info in VARIABEL.values():
        assert {"kolom", "label", "satuan", "agregasi"} <= set(info)
        assert info["agregasi"] in {"rata", "total"}


# ---------------------------------------------------------------------------
# Unduhan dataset (memakai URL file:// agar tidak butuh internet)
# ---------------------------------------------------------------------------
def test_unduh_dataset_tidak_mengunduh_jika_file_sudah_ada(tmp_path):
    tujuan = tmp_path / "ada.parquet"
    tujuan.write_bytes(b"PAR1 isi lama")
    assert unduh_dataset(tujuan, url="http://alamat-yang-tidak-ada.invalid/x.parquet") == tujuan
    assert tujuan.read_bytes() == b"PAR1 isi lama"


def test_unduh_dataset_menyalin_file_parquet(tmp_path, file_tiruan):
    tujuan = tmp_path / "data" / "cuaca.parquet"
    unduh_dataset(tujuan, url=file_tiruan.as_uri())
    assert tujuan.read_bytes() == file_tiruan.read_bytes()
    assert list(tujuan.parent.iterdir()) == [tujuan]  # file sementara sudah dibersihkan


def test_unduh_dataset_menolak_file_bukan_parquet(tmp_path):
    palsu = tmp_path / "palsu.html"
    palsu.write_bytes(b"<html>Not Found</html>")
    tujuan = tmp_path / "data" / "cuaca.parquet"
    with pytest.raises(RuntimeError):
        unduh_dataset(tujuan, url=palsu.as_uri())
    assert not tujuan.exists()
    assert list(tujuan.parent.iterdir()) == []