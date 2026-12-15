"""Unit test otomatis untuk src/queries.py (Data Backend).

Jalankan dari akar repo:
    python -m pytest -q
"""

import duckdb
import pytest

from src import queries as q


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE transaksi AS
        SELECT 'Wilayah ' || (range % 3)                          AS wilayah,
               DATE '2026-01-01' + INTERVAL (range % 10) DAYS     AS tanggal,
               range * 1.0                                        AS nilai_metrik,
               CASE WHEN range % 4 = 0 THEN 'A' ELSE 'B' END      AS kategori
        FROM range(100)
    """)
    con.execute("""
        CREATE TABLE berita_dummy AS
        SELECT
            range AS id,
            CASE (range % 3)
                WHEN 0 THEN 'tempo'
                WHEN 1 THEN 'kompas'
                ELSE 'detik'
            END AS source,
            CASE (range % 2)
                WHEN 0 THEN 'nasional'
                ELSE 'bisnis'
            END AS kanal,
            'Berita Utama Nasional Nomor ' || range AS title,
            'Ringkasan berita ke-' || range AS summary,
            'https://nasional.contoh.id/artikel-' || range AS url,
            TIMESTAMP '2023-01-01 08:00:00' + INTERVAL (range * 6) HOURS AS date,
            100 + (range * 5) AS jumlah_kata
        FROM range(60)
    """)
    return con


def test_ringkasan_wilayah_satu_baris_per_wilayah(con):
    hasil = q.query_ringkasan_wilayah(con)
    assert hasil.height == 3
    assert hasil["total_transaksi"].sum() == 100


def test_agregasi_temporal_harian_terurut(con):
    hasil = q.query_agregasi_temporal(con, interval="1 DAY")
    assert hasil.height == 10
    assert hasil["periode_waktu"].is_sorted()


def test_distribusi_kategori_total_100_persen(con):
    hasil = q.query_distribusi_kategori(con)
    assert hasil["persentase_kontribusi"].sum() == pytest.approx(100.0)


def test_kpi_berita_tanpa_filter(con):
    hasil = q.query_kpi_berita(con, source_expr="berita_dummy")
    assert hasil["total_artikel"][0] == 60
    assert hasil["total_portal"][0] == 3
    assert hasil["rata_kata"][0] > 0


def test_filter_portal_dan_kata_kunci_berparameter(con):
    hasil = q.query_perbandingan_portal(
        con,
        source_expr="berita_dummy",
        sources=["tempo", "kompas"],
        keyword="nomor 1",
    )
    assert hasil.height <= 2
    assert set(hasil["source"].to_list()).issubset({"tempo", "kompas"})


def test_tren_berita_dan_moving_average(con):
    tren = q.query_tren_berita(con, source_expr="berita_dummy", interval="DAY")
    assert tren["periode_waktu"].is_sorted()
    tren_ma = q.hitung_moving_average_polars(tren, col_name="volume_artikel", window_size=3)
    assert "ma_3d" in tren_ma.columns
    assert tren_ma["ma_3d"].null_count() == 0


def test_distribusi_kanal_persentase_valid(con):
    hasil = q.query_distribusi_kanal(con, source_expr="berita_dummy")
    assert hasil.height == 2
    assert hasil["persentase"].sum() == pytest.approx(100.0)


def test_filter_kosong_tidak_error(con):
    sampel = q.query_sampel_artikel(
        con,
        source_expr="berita_dummy",
        keyword="kata_kunci_tidak_mungkin_ada_xyz",
    )
    assert sampel.is_empty()