"""Tes fungsi kueri di src/queries.py memakai dataset tiruan dari conftest.py.

Jawaban yang diharapkan dihitung lewat koneksi DuckDB terpisah (fixture `con_mentah`)
langsung ke file Parquet, lalu dibandingkan dengan hasil fungsi di src/queries.py.

Jalankan dari folder repo:
    python -m pytest -q
"""

from __future__ import annotations

from datetime import date

import pytest

from src import queries as q

JAWA_2025 = q.FilterCuaca(wilayah=["Jawa"], tanggal_mulai=date(2025, 1, 1), tanggal_akhir=date(2025, 12, 31))


def satu_nilai(con, sql: str):
    return con.execute(sql).fetchone()[0]


# ---------------------------------------------------------------------------
# FilterCuaca
# ---------------------------------------------------------------------------
def test_filter_kosong_tidak_memfilter():
    where, params = q.FilterCuaca().ke_sql()
    assert where == "TRUE"
    assert params == []


def test_filter_list_diubah_ke_tuple_dan_bisa_di_hash():
    f = q.FilterCuaca(wilayah=["Jawa", "Papua"], kota=["Jakarta"])
    assert f.wilayah == ("Jawa", "Papua")
    assert f.kota == ("Jakarta",)
    hash(f)  # wajib bisa di-hash agar @st.cache_data berfungsi


def test_filter_memakai_parameter_bukan_teks_sql():
    where, params = q.FilterCuaca(kota=["Jum'at"]).ke_sql()
    assert "Jum'at" not in where
    assert params == ["Jum'at"]


def test_tahun_sebelumnya():
    assert q.FilterCuaca().tahun_sebelumnya() is None  # 2020 di luar cakupan data
    f = q.FilterCuaca(tanggal_mulai=date(2024, 2, 29), tanggal_akhir=date(2024, 12, 31))
    lalu = f.tahun_sebelumnya()
    assert lalu.tanggal_mulai == date(2023, 2, 28)
    assert lalu.tanggal_akhir == date(2023, 12, 31)


# ---------------------------------------------------------------------------
# Koneksi dan pembatasan data
# ---------------------------------------------------------------------------
def test_data_dibatasi_2021_sampai_2025(con_mentah):
    # Data tiruan memang punya beberapa jam di 2026 waktu lokal, seperti data asli.
    assert satu_nilai(con_mentah, "SELECT COUNT(*) FROM mentah WHERE tahun = 2026") > 0
    hasil = q.tren_temporal(q.FilterCuaca(), "suhu", "tahun")
    assert sorted(d.year for d in hasil["periode"].to_list()) == [2024, 2025]


def test_daftar_lokasi_dan_kategori(con_mentah):
    lokasi = q.daftar_lokasi()
    assert lokasi.height == 4
    assert set(lokasi["kota"].to_list()) == {"Jakarta", "Bandung", "Makassar", "Jayapura"}
    kategori = q.daftar_kategori()
    assert "Hujan Lebat" in kategori
    assert kategori == sorted(kategori)


def test_profil_dataset_berisi_semua_kolom():
    assert q.profil_dataset().height == 22


# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------
def test_kpi_semua_data(con_mentah):
    kpi = q.kpi_ringkasan(q.FilterCuaca())
    harapan = satu_nilai(con_mentah, "SELECT COUNT(*) FROM mentah WHERE tahun BETWEEN 2021 AND 2025")
    assert kpi["jumlah_jam"] == harapan
    assert kpi["jumlah_kota"] == 4
    assert kpi["suhu_rata_delta"] is None  # tidak ada data tahun sebelumnya


def test_kpi_jawa_2025(con_mentah):
    kpi = q.kpi_ringkasan(JAWA_2025)
    harapan = con_mentah.execute(
        "SELECT COUNT(*), AVG(suhu_c), MAX(suhu_c) FROM mentah WHERE wilayah = 'Jawa' AND tahun = 2025"
    ).fetchone()
    assert kpi["jumlah_jam"] == harapan[0] == 2 * 8760
    assert kpi["suhu_rata"] == pytest.approx(harapan[1])
    assert kpi["suhu_maks"] == pytest.approx(harapan[2])
    assert kpi["suhu_maks_kota"] in {"Jakarta", "Bandung"}
    # 2024 tersedia, jadi perbandingan dengan tahun sebelumnya harus terisi.
    lalu = satu_nilai(con_mentah, "SELECT AVG(suhu_c) FROM mentah WHERE wilayah = 'Jawa' AND tahun = 2024")
    assert kpi["suhu_rata_delta"] == pytest.approx(harapan[1] - lalu)


def test_kpi_tanpa_data_tidak_error():
    kpi = q.kpi_ringkasan(q.FilterCuaca(kota=["Jum'at"]))
    assert kpi["jumlah_jam"] == 0
    assert kpi["suhu_rata"] is None


# ---------------------------------------------------------------------------
# Tab 1: tren temporal
# ---------------------------------------------------------------------------
def test_tren_bulanan_24_bulan():
    hasil = q.tren_temporal(q.FilterCuaca(), "suhu", "bulan")
    assert hasil.columns == ["periode", "nilai"]
    assert hasil.height == 24


def test_tren_per_kota():
    hasil = q.tren_temporal(JAWA_2025, "curah_hujan", "bulan", per_kota=True)
    assert hasil.columns == ["periode", "kota", "nilai"]
    assert hasil.height == 2 * 12


def test_interval_tidak_dikenal():
    with pytest.raises(ValueError):
        q.tren_temporal(q.FilterCuaca(), "suhu", "dekade")


def test_variabel_tidak_dikenal():
    with pytest.raises(ValueError):
        q.tren_temporal(q.FilterCuaca(), "suhu; DROP VIEW cuaca", "hari")


def test_moving_average_dan_lag():
    df = q.tren_temporal(q.FilterCuaca(), "suhu", "bulan")
    ma = q.tambah_moving_average(df, jendela=3)
    assert "ma_3" in ma.columns
    assert ma["ma_3"].null_count() == 2  # dua bulan pertama belum punya 3 data
    lag = q.tambah_lag(df, lag=12)
    assert {"lag_12", "selisih_lag_12"} <= set(lag.columns)
    assert lag["lag_12"].null_count() == 12


def test_peringkat_kota_bulanan():
    hasil = q.peringkat_kota_bulanan(q.FilterCuaca(), "suhu", n=2)
    assert hasil.height == 24 * 2
    assert hasil["peringkat"].max() <= 2


def test_hujan_kumulatif_naik_terus():
    hasil = q.hujan_kumulatif_tahunan(JAWA_2025)
    jakarta = hasil.filter(hasil["kota"] == "Jakarta")
    assert jakarta.height == 365
    kumulatif = jakarta["hujan_kumulatif_mm"].to_list()
    assert kumulatif == sorted(kumulatif)
    assert kumulatif[-1] == pytest.approx(jakarta["hujan_mm"].sum())


# ---------------------------------------------------------------------------
# Tab 2: distribusi & anomali
# ---------------------------------------------------------------------------
def test_distribusi_urutan_statistik():
    hasil = q.distribusi_per_provinsi(q.FilterCuaca(), "suhu")
    assert hasil.height == 4
    for baris in hasil.iter_rows(named=True):
        assert baris["minimum"] <= baris["q1"] <= baris["median"] <= baris["q3"] <= baris["maksimum"]
    # Bandung (dataran tinggi) dibuat paling sejuk di data tiruan.
    assert hasil["provinsi"].to_list()[-1] == "Jawa Barat"


def test_heatmap_24_jam_x_12_bulan():
    hasil = q.heatmap_jam_bulan(q.FilterCuaca(), "curah_hujan")
    assert hasil.shape == (24, 13)
    assert hasil.columns == ["jam"] + [str(b) for b in range(1, 13)]
    assert hasil["jam"].to_list() == list(range(24))


def test_kejadian_ekstrem():
    hasil = q.kejadian_ekstrem(q.FilterCuaca(), "curah_hujan", persentil=0.99, batas=50)
    assert 0 < hasil.height <= 50
    assert (hasil["nilai"] >= hasil["ambang"]).all()
    z = hasil["z_score"].drop_nulls().to_list()
    assert z == sorted(z, reverse=True)


def test_kejadian_ekstrem_arah_bawah():
    hasil = q.kejadian_ekstrem(q.FilterCuaca(), "suhu", arah="bawah", batas=20)
    assert (hasil["nilai"] <= hasil["ambang"]).all()
    with pytest.raises(ValueError):
        q.kejadian_ekstrem(q.FilterCuaca(), "suhu", arah="samping")


# ---------------------------------------------------------------------------
# Tab 3 & 4
# ---------------------------------------------------------------------------
def test_ringkasan_per_kota_hujan_sama_dengan_total(con_mentah):
    hasil = q.ringkasan_per_kota(JAWA_2025, "curah_hujan")
    assert hasil.height == 2
    for baris in hasil.iter_rows(named=True):
        harapan = con_mentah.execute(
            "SELECT SUM(curah_hujan_mm), SUM(CASE WHEN kategori_cuaca = 'Hujan Lebat' THEN 1 ELSE 0 END) "
            "FROM mentah WHERE kota = ? AND tahun = 2025",
            [baris["kota"]],
        ).fetchone()
        assert baris["nilai"] == pytest.approx(harapan[0])
        assert baris["jam_hujan_lebat"] == harapan[1]


def test_data_detail_dibatasi_dan_terurut():
    hasil = q.data_detail(q.FilterCuaca(), batas=50)
    assert hasil.height == 50
    waktu = hasil["waktu_lokal"].to_list()
    assert waktu == sorted(waktu)


def test_ringkasan_harian_satu_baris_per_kota_per_hari():
    hasil = q.ringkasan_harian(JAWA_2025)
    assert hasil.height == 2 * 365
    assert hasil.select(["tanggal", "kota"]).is_duplicated().sum() == 0