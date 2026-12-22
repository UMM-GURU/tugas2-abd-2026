"""Unit test otomatis untuk query engine DuckDB (`src/queries.py`) dan analitik (`src/analitik.py`).

Jalankan dari akar repo:
    python -m pytest -q

Seluruh test memakai tabel kecil buatan di memori (tanpa mengunduh dataset 542 MB)
agar berjalan cepat dan andal di GitHub Actions CI.
"""
from __future__ import annotations

from datetime import date, timedelta

import duckdb
import polars as pl
import pytest

from src import analitik
from src import queries as q


@pytest.fixture
def con_berita():
    """Buat tabel `berita` sintetis di DuckDB in-memory dengan skema identik produksi."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE berita AS
        SELECT
            DATE '2025-10-01' + INTERVAL (range % 45) DAYS AS tanggal,
            CASE
                WHEN range % 6 = 0 THEN 'Banjir bandang melanda pusat kota'
                WHEN range % 6 = 1 THEN 'Pemilu kepala daerah berjalan tertib'
                WHEN range % 6 = 2 THEN 'Polisi tangkap tersangka korupsi proyek'
                WHEN range % 6 = 3 THEN 'APBD daerah fokus subsidi dan inflasi'
                WHEN range % 6 = 4 THEN 'Timnas raih juara liga nasional'
                ELSE 'Festival budaya daerah ramai pengunjung'
            END || ' #' || range AS news_title,
            CASE
                WHEN range % 4 = 0 THEN 'rri.co.id'
                WHEN range % 4 = 1 THEN 'tribunnews.com'
                WHEN range % 4 = 2 THEN 'detik.com'
                ELSE 'jawapos.com'
            END AS news_hostname,
            CASE
                WHEN range % 3 = 0 THEN 'Kota Malang'
                WHEN range % 3 = 1 THEN 'Kota Medan'
                ELSE 'Kota Semarang'
            END AS news_kabkot,
            length('Judul sampel berita #' || range) AS panjang_judul,
            CASE
                WHEN range % 6 = 0 THEN 'Bencana'
                WHEN range % 6 = 1 THEN 'Politik'
                WHEN range % 6 = 2 THEN 'Kriminal'
                WHEN range % 6 = 3 THEN 'Ekonomi/APBD'
                WHEN range % 6 = 4 THEN 'Olahraga'
                ELSE 'Sosial/Budaya'
            END AS isu
        FROM range(180)
    """)
    return con


def test_klasifikasi_isu_kategori_utama():
    assert q.klasifikasi_isu("Banjir dan tanah longsor di Jawa Timur") == "Bencana"
    assert q.klasifikasi_isu("Hasil Pemilu dan Pilkada serentak") == "Politik"
    assert q.klasifikasi_isu("Polisi ungkap kasus pencurian motor") == "Kriminal"
    assert q.klasifikasi_isu("Pembahasan APBD dan inflasi tahun depan") == "Ekonomi/APBD"
    assert q.klasifikasi_isu("Timnas cetak gol kemenangan di final") == "Olahraga"
    assert q.klasifikasi_isu("Festival budaya dan pendidikan daerah") == "Sosial/Budaya"
    assert q.klasifikasi_isu("Cuaca cerah di akhir pekan") == "Lainnya"
    assert q.klasifikasi_isu("") == "Lainnya"
    assert q.klasifikasi_isu(None) == "Lainnya"


def test_bangun_filter_sql_memakai_parameter():
    where, params = q.bangun_filter_sql(
        wilayah=["Kota Malang", "Kota O'Brien"],
        isu=["Bencana"],
        portal=["rri.co.id"],
        tanggal_awal=date(2025, 10, 1),
        tanggal_akhir=date(2025, 11, 30),
    )
    assert where.count("?") == len(params) == 6
    assert "Kota O'Brien" not in where
    assert "Kota O'Brien" in params


def test_ringkasan_dashboard_dan_filter_terpadu(con_berita):
    hasil = q.ambil_ringkasan_dashboard(
        con_berita,
        wilayah=["Kota Malang"],
        isu=["Bencana", "Politik"],
        portal=[],
        tanggal_awal=date(2025, 10, 1),
        tanggal_akhir=date(2025, 12, 31),
        granularitas="harian",
    )
    kpi = hasil["kpi"].to_dicts()[0]
    assert kpi["total_artikel"] == 30
    assert kpi["jumlah_wilayah"] == 1
    assert set(hasil["per_isu"]["isu"].to_list()) == {"Bencana"}
    assert hasil["top_wilayah"]["wilayah"].to_list() == ["Kota Malang"]


def test_tren_temporal_terurut_dan_moving_average(con_berita):
    where, params = q.bangun_filter_sql([], [], [], date(2025, 10, 1), date(2025, 12, 31))
    tren = q.query_tren_temporal(con_berita, where, params, granularitas="harian")
    assert tren.height == 45
    assert tren["periode"].is_sorted()

    tren_ma = q.hitung_moving_average_polars(tren, col_name="volume", window_size=7)
    assert "ma_7" in tren_ma.columns
    assert tren_ma["ma_7"].null_count() == 0


def test_distribusi_isu_dan_pareto_portal_100_persen(con_berita):
    where, params = q.bangun_filter_sql([], [], [], date(2025, 10, 1), date(2025, 12, 31))
    per_isu = q.query_distribusi_isu(con_berita, where, params)
    assert per_isu["persen"].sum() == pytest.approx(100.0, abs=0.1)

    pareto = q.query_pareto_portal(con_berita, where, params, batas=20)
    assert pareto.height == 4
    assert pareto["persen_kumulatif"].is_sorted()
    assert pareto["persen_kumulatif"][-1] == pytest.approx(100.0, abs=0.1)


def test_filter_kosong_mengembalikan_nol_tanpa_error(con_berita):
    hasil = q.ambil_ringkasan_dashboard(
        con_berita,
        wilayah=["Kota Tidak Ada"],
        isu=[],
        portal=[],
        tanggal_awal=date(2025, 10, 1),
        tanggal_akhir=date(2025, 12, 31),
        granularitas="bulanan",
    )
    assert hasil["kpi"]["total_artikel"][0] == 0
    assert hasil["tren"].is_empty()
    assert hasil["sampel"].is_empty()


def test_analitik_peramalan_dan_deteksi_anomali():
    mulai = date(2025, 10, 1)
    n_hari = 60
    volume = [100 + (i % 7) * 5 for i in range(n_hari)]
    volume[30] = 650  # suntik satu hari lonjakan anomali ekstrem
    deret = pl.DataFrame({
        "tanggal": [mulai + timedelta(days=i) for i in range(n_hari)],
        "volume": volume,
    })

    peramalan = analitik.latih_peramalan(deret)
    assert peramalan["metrik"] is not None
    assert peramalan["metrik"]["rmse"] >= 0
    assert peramalan["metrik"]["n_latih"] > 0 and peramalan["metrik"]["n_uji"] > 0
    assert peramalan["ramalan"].height == 7

    anomali = analitik.deteksi_anomali(deret)
    assert anomali["metrik"] is not None
    assert anomali["metrik"]["n_anomali"] >= 1
    assert 0.0 <= anomali["metrik"]["f1"] <= 1.0
    assert bool(anomali["tabel"]["anomali"][30]) is True


def test_analitik_data_pendek_tidak_dilatih():
    deret_pendek = pl.DataFrame({
        "tanggal": [date(2025, 10, 1) + timedelta(days=i) for i in range(10)],
        "volume": [50] * 10,
    })
    assert analitik.latih_peramalan(deret_pendek)["metrik"] is None
    assert analitik.deteksi_anomali(deret_pendek)["metrik"] is None
