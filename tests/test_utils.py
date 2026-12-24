"""Tes fungsi bantu di src/utils.py (tidak butuh dataset)."""

from __future__ import annotations

import math

import pytest

from src.utils import VARIABEL, format_angka, format_delta, format_nilai, format_persen, info_variabel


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