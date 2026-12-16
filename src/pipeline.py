"""Pipeline data dashboard berita politik.

Membungkus DuckDB in-process di atas Parquet hasil pembersihan Tugas 1, plus
klasifikasi isu sederhana berbasis kata kunci pada judul berita.

Kolom `news_intent` pada dataset terbukti rusak (string JSON bertingkat), jadi
kategori isu dibangun sendiri lewat pencocokan kata kunci `news_title`.
"""
from __future__ import annotations

import re
from pathlib import Path

import duckdb
import polars as pl

# Lokasi parquet bersih (di-gitignore, wajib ada saat menjalankan dashboard).
DEFAULT_PARQUET = Path("data/processed/berita_politik_640rb.parquet")

# Sumber cadangan di Hugging Face Datasets (publik, no-token). Dipakai saat
# deploy (HuggingFace Spaces) yang tidak menyertakan parquet di dalam repo.
HF_REPO_ID = "althof/tugas2-data"
HF_FILENAME = "berita_politik_640rb.parquet"

# Rentang tanggal wajar. Data mentah memuat tanggal rusak (tahun 1 sampai 2265)
# sehingga dibatasi di sini agar agregasi temporal tidak tercemar.
TANGGAL_MIN = "2024-01-01"
TANGGAL_MAX = "2026-12-31"

# Pemetaan kata kunci -> kategori isu. Dievaluasi berurutan; kategori pertama
# yang cocok menang, sisanya jatuh ke 'Lainnya'.
KATA_KUNCI_ISU: list[tuple[str, list[str]]] = [
    ("Bencana", ["gempa", "banjir", "longsor", "erupsi", "gunung", "tsunami",
                 "bencana", "cuaca ekstrem", "angin puting beliung", "kebakaran hutan"]),
    ("Politik", ["pemilu", "pilkada", "dprd", "gubernur", "walikota", "bupati",
                 "presiden", "dpr", "parlemen", "koalisi", "pemilih", "suara",
                 "kampanye", "partai", "politik"]),
    ("Kriminal", ["pencurian", "pembunuhan", "penganiayaan", "narkoba", "penipuan",
                  "korupsi", "otobus", "kecelakaan", "tabrak", "polisi", "tersangka",
                  "penjara", "kasus", "peretasan"]),
    ("Ekonomi/APBD", ["apbd", "anggaran", "dana", "rp", "ekonomi", "inflasi", "pajak",
                      "umkm", "investasi", "pengangguran", "harga", "subsidi"]),
    ("Olahraga", ["piala", "liga", "pertandingan", "gol", "final", "timnas",
                  "olahraga", "juara", "sepak bola"]),
    ("Sosial/Budaya", ["budaya", "festival", "seni", "pendidikan", "sekolah",
                       "kesehatan", "rumah sakit", "wisata", "agama", "sosial"]),
]

_KAMUS_KATA_KUNCI = {kat: re.compile("|".join(map(re.escape, kws)), re.IGNORECASE)
                     for kat, kws in KATA_KUNCI_ISU}


def _ekspresi_sql_isu() -> str:
    """Bangun ekspresi CASE WHEN SQL untuk klasifikasi isu dari judul.

    Mengembalikan string ekspresi yang mengevaluasi ke nama kategori. Kategori
    dievaluasi berurutan sama seperti fungsi `klasifikasi_isu` agar hasil SQL
    dan Python konsisten.

    Returns:
        Ekspresi SQL CASE ... END yang menghasilkan nama kategori isu.
    """
    cabang = []
    for kategori, kata_kunci in KATA_KUNCI_ISU:
        kondisi = " OR ".join(
            f"lower(news_title) LIKE '%{k.lower().replace(chr(39), chr(39)*2)}%'"
            for k in kata_kunci
        )
        cabang.append(f"WHEN ({kondisi}) THEN '{kategori}'")
    return "CASE " + " ".join(cabang) + " ELSE 'Lainnya' END"


def klasifikasi_isu(judul: str) -> str:
    """Petakan judul berita ke satu kategori isu utama.

    Args:
        judul: Teks judul berita.

    Returns:
        Nama kategori (misal 'Bencana') atau 'Lainnya' bila tak ada yang cocok.
    """
    if not judul:
        return "Lainnya"
    for kategori, pola in _KAMUS_KATA_KUNCI.items():
        if pola.search(judul):
            return kategori
    return "Lainnya"


def _daftar_isu() -> list[str]:
    """Daftar urut kategori isu yang tersedia."""
    return [kat for kat, _ in KATA_KUNCI_ISU] + ["Lainnya"]


def _view_sql(path: str) -> str:
    """SQL untuk membuat VIEW ber-parameter di atas parquet.

    Kolom berat (news_text) sengaja tidak dipilih agar kueri agregasi tetap
    hemat memori; kolom itu hanya ditarik pada tabel sampel.
    """
    return f"""
        CREATE OR REPLACE VIEW berita AS
        WITH dasar AS (
            SELECT
                CAST(news_date AS DATE) AS tanggal,
                news_title,
                news_hostname,
                news_kabkot,
                length(news_text) AS panjang_teks
            FROM read_parquet('{path}')
            WHERE news_date IS NOT NULL
              AND CAST(news_date AS DATE) BETWEEN DATE '{TANGGAL_MIN}' AND DATE '{TANGGAL_MAX}'
        )
        SELECT *, {_ekspresi_sql_isu()} AS isu FROM dasar
    """


def _pastikan_parquet(path: Path) -> Path:
    """Pastikan parquet tersedia; unduh dari HF bila file lokal tidak ada.

    Deploy (HuggingFace Spaces) tidak menyertakan parquet karena di-gitignore.
    File diunduh sekali lalu di-cache oleh huggingface_hub.

    Args:
        path: Lokasi parquet lokal yang diinginkan.

    Returns:
        Path parquet yang benar-benar ada di disk.
    """
    if path.exists():
        return path

    import logging

    from huggingface_hub import hf_hub_download

    logging.getLogger(__name__).info(
        "Parquet lokal tidak ditemukan di %s; mengunduh dari %s/%s",
        path, HF_REPO_ID, HF_FILENAME,
    )
    return Path(hf_hub_download(
        repo_id=HF_REPO_ID,
        filename=HF_FILENAME,
        repo_type="dataset",
    ))


def buat_koneksi(path: str | Path = DEFAULT_PARQUET) -> duckdb.DuckDBPyConnection:
    """Buka koneksi DuckDB in-memory dengan VIEW ber-parameter di atas parquet.

    Args:
        path: Lokasi file parquet bersih.

    Returns:
        Koneksi DuckDB yang siap dipakai untuk kueri agregasi.
    """
    con = duckdb.connect()
    path = _pastikan_parquet(Path(path))
    con.sql(_view_sql(str(path)))
    return con


def _filter_ekspresi(wilayah: list[str], isu: list[str], portal: list[str],
                     tanggal_awal, tanggal_akhir) -> str:
    """Bangun klausa WHERE aman dari daftar filter yang dipilih pengguna.

    Args:
        wilayah: Daftar kab/kota terpilih (kosong = semua).
        isu: Daftar kategori isu terpilih (kosong = semua).
        portal: Daftar hostname portal terpilih (kosong = semua).
        tanggal_awal: Batas awal rentang tanggal.
        tanggal_akhir: Batas akhir rentang tanggal.

    Returns:
        String klausa WHERE yang bisa disisipkan ke kueri agregasi.
    """
    klausa = [f"tanggal BETWEEN DATE '{tanggal_awal}' AND DATE '{tanggal_akhir}'"]
    if wilayah:
        nilai = ", ".join("'" + w.replace("'", "''") + "'" for w in wilayah)
        klausa.append(f"news_kabkot IN ({nilai})")
    if isu:
        nilai = ", ".join("'" + i.replace("'", "''") + "'" for i in isu)
        klausa.append(f"isu IN ({nilai})")
    if portal:
        nilai = ", ".join("'" + p.replace("'", "''") + "'" for p in portal)
        klausa.append(f"news_hostname IN ({nilai})")
    return " AND ".join(klausa)


def filter_ekspresi(wilayah: list[str], isu: list[str], portal: list[str],
                    tanggal_awal, tanggal_akhir) -> str:
    """Alias publik `_filter_ekspresi` untuk modul analitik lanjutan."""
    return _filter_ekspresi(wilayah, isu, portal, tanggal_awal, tanggal_akhir)


def ambil_ringkasan_dashboard(con: duckdb.DuckDBPyConnection, wilayah: list[str],
                              isu: list[str], portal: list[str], tanggal_awal,
                              tanggal_akhir, granularitas: str = "harian") -> dict:
    """Hitung seluruh agregat dashboard untuk satu kombinasi filter.

    Args:
        con: Koneksi DuckDB aktif.
        wilayah: Filter kab/kota.
        isu: Filter kategori isu.
        portal: Filter portal penerbit.
        tanggal_awal: Batas awal tanggal.
        tanggal_akhir: Batas akhir tanggal.
        granularitas: 'harian', 'mingguan', atau 'bulanan'.

    Returns:
        Dict berisi KPI, tren, distribusi isu, top wilayah, pareto portal, dan
        tabel sampel — semuanya sudah berupa DataFrame Polars ringkas.
    """
    where = _filter_ekspresi(wilayah, isu, portal, tanggal_awal, tanggal_akhir)
    bucket = {"harian": "day", "mingguan": "week", "bulanan": "month"}[granularitas]

    kpi = con.sql(f"""
        SELECT
            count(*) AS total_artikel,
            round(avg(panjang_teks), 1) AS rata_panjang,
            count(DISTINCT news_hostname) AS jumlah_portal,
            count(DISTINCT news_kabkot) AS jumlah_wilayah
        FROM berita WHERE {where}
    """).pl()

    tren = con.sql(f"""
        SELECT date_trunc('{bucket}', tanggal) AS periode, count(*) AS volume
        FROM berita WHERE {where}
        GROUP BY 1 ORDER BY 1
    """).pl()

    per_isu = con.sql(f"""
        SELECT isu, count(*) AS jumlah,
               round(avg(panjang_teks), 1) AS rata_panjang
        FROM berita WHERE {where}
        GROUP BY 1 ORDER BY jumlah DESC
    """).pl()

    top_wilayah = con.sql(f"""
        SELECT news_kabkot AS wilayah, count(*) AS jumlah
        FROM berita WHERE {where} AND news_kabkot IS NOT NULL
        GROUP BY 1 ORDER BY jumlah DESC LIMIT 20
    """).pl()

    pareto_portal = con.sql(f"""
        WITH hitung AS (
            SELECT news_hostname AS portal, count(*) AS jumlah
            FROM berita WHERE {where}
            GROUP BY 1 ORDER BY jumlah DESC LIMIT 20
        )
        SELECT portal, jumlah,
               round(jumlah * 100.0 / sum(jumlah) OVER (), 2) AS persen,
               round(sum(jumlah) OVER (ORDER BY jumlah DESC
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0
                    / sum(jumlah) OVER (), 2) AS persen_kumulatif
        FROM hitung ORDER BY jumlah DESC
    """).pl()

    sampel = con.sql(f"""
        SELECT tanggal, news_title AS judul, news_hostname AS portal,
               news_kabkot AS wilayah, isu, panjang_teks
        FROM berita WHERE {where}
        ORDER BY panjang_teks DESC LIMIT 1000
    """).pl()

    return {"kpi": kpi, "tren": tren, "per_isu": per_isu, "top_wilayah": top_wilayah,
            "pareto_portal": pareto_portal, "sampel": sampel}


def ambil_daftar_isu(con: duckdb.DuckDBPyConnection, batas: int = 50) -> list[str]:
    """Ambil daftar kategori isu untuk filter sidebar.

    Args:
        con: Koneksi DuckDB aktif.
        batas: Batas jumlah nilai (tidak dipakai untuk kategori, disertakan agar
            tanda tangan seragam dengan fungsi filter lain).

    Returns:
        Daftar nama kategori isu.
    """
    return _daftar_isu()


def ambil_daftar_wilayah(con: duckdb.DuckDBPyConnection, batas: int = 50) -> list[str]:
    """Ambil kab/kota terpopuler untuk filter sidebar.

    Args:
        con: Koneksi DuckDB aktif.
        batas: Jumlah kab/kota teratas yang dikembalikan.

    Returns:
        Daftar nama kab/kota berdasarkan jumlah artikel terbanyak.
    """
    hasil = con.sql(f"""
        SELECT news_kabkot FROM berita
        WHERE news_kabkot IS NOT NULL
        GROUP BY 1 ORDER BY count(*) DESC LIMIT {int(batas)}
    """).pl()
    return hasil["news_kabkot"].to_list()


def ambil_daftar_portal(con: duckdb.DuckDBPyConnection, batas: int = 20) -> list[str]:
    """Ambil portal penerbit terpopuler untuk filter sidebar.

    Args:
        con: Koneksi DuckDB aktif.
        batas: Jumlah portal teratas yang dikembalikan.

    Returns:
        Daftar hostname portal berdasarkan jumlah artikel terbanyak.
    """
    hasil = con.sql(f"""
        SELECT news_hostname FROM berita
        WHERE news_hostname IS NOT NULL
        GROUP BY 1 ORDER BY count(*) DESC LIMIT {int(batas)}
    """).pl()
    return hasil["news_hostname"].to_list()


def ambil_rentang_tanggal(con: duckdb.DuckDBPyConnection) -> tuple:
    """Ambil batas tanggal wajar dari data untuk default date picker.

    Args:
        con: Koneksi DuckDB aktif.

    Returns:
        Pasangan (tanggal_terkecil, tanggal_terbesar) pada data.
    """
    hasil = con.sql("""
        SELECT min(tanggal) AS awal, max(tanggal) AS akhir FROM berita
    """).pl()
    return hasil["awal"][0], hasil["akhir"][0]
