import pytest

from src import queries as q


@pytest.fixture
def con():
    conn = q.get_koneksi(use_httpfs=False)
    yield conn
    conn.close()


def test_filter_berparameter_hanya_wilayah_terpilih(con, data_lokal):
    df = q.query_tren_bulanan(
        con,
        pulau=["Jawa"],
        variabel="hujan",
        base_path=data_lokal,
    )
    assert df.height > 0
    assert set(df["pulau"].to_list()) == {"Jawa"}
    assert "ma_3b" in df.columns
    assert "sifat_hujan" in df.columns


def test_sql_injection_mengembalikan_nol_baris_tanpa_error(con, data_lokal):
    df = q.query_heatmap_anomali(
        con,
        pulau=["Jawa' OR '1'='1"],
        base_path=data_lokal,
    )
    assert df.height == 0


def test_whitelist_variabel_menolak_kolom_tidak_valid():
    assert q.validasi_variabel("hujan") == "hujan_mm"
    assert q.validasi_variabel("neraca") == "neraca_air_mm"
    assert q.validasi_variabel("suhu") == "tmean"
    with pytest.raises(ValueError, match="tidak valid"):
        q.validasi_variabel("kolom_palsu; DROP TABLE")


def test_query_lainnya_dan_korelasi_lag(con, data_lokal):
    kpi = q.query_kpi(con, pulau=["Jawa"], base_path=data_lokal)
    assert kpi.height == 1

    peta = q.query_peta_grid(con, pulau=["Jawa"], base_path=data_lokal)
    assert peta.height > 0

    harian = q.query_seri_harian_grid(con, grid_id="G1", base_path=data_lokal)
    assert harian.height > 0

    tabel = q.query_tabel_detail(con, limit=10, base_path=data_lokal)
    assert 0 < tabel.height <= 10

    iklim = q.query_indeks_iklim(con, base_path=data_lokal)
    tren = q.query_tren_bulanan(con, base_path=data_lokal)
    korelasi = q.hitung_korelasi_lag(tren, iklim, max_lag=3)
    assert korelasi.height > 0
