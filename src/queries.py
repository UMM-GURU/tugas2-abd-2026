"""Query engine DuckDB berparameter (?) dan transformasi Polars untuk dashboard.

Seluruh agregasi berat dijalankan in-process oleh DuckDB di atas Parquet olahan
yang dipublikasikan di HuggingFace Datasets (`hf://`) atau berkas lokal bila
tersedia. Kolom `news_text` (±500 MB) sengaja tidak ditarik saat runtime berkat
Parquet column pruning agar penggunaan memori tetap hemat (~115 MB) di
Streamlit Community Cloud.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Sequence

import duckdb
import polars as pl

# Sumber utama di HuggingFace Datasets publik (tanpa token, dibaca lewat hf://).
HF_REPO_ID = "althof/tugas2-data"
HF_FILENAME = "berita_politik_640rb.parquet"
HF_PARQUET_URL = f"hf://datasets/{HF_REPO_ID}/{HF_FILENAME}"

# Lokasi berkas lokal opsional untuk pengembangan offline (di-gitignore).
DEFAULT_PARQUET = Path("data/processed/berita_politik_640rb.parquet")

# Rentang tanggal wajar; data mentah memuat tanggal rusak (tahun 1 s.d. 2265).
TANGGAL_MIN = "2024-01-01"
TANGGAL_MAX = "2026-12-31"

# Granularitas waktu yang diizinkan untuk date_trunc DuckDB.
_BUCKET_WAKTU = {
    "harian": "day",
    "mingguan": "week",
    "bulanan": "month",
}

# Pemetaan kata kunci judul -> kategori isu (dievaluasi berurutan).
KATA_KUNCI_ISU: list[tuple[str, list[str]]] = [
    (
        "Bencana",
        [
            "gempa", "banjir", "longsor", "erupsi", "gunung", "tsunami",
            "bencana", "cuaca ekstrem", "angin puting beliung", "kebakaran hutan",
        ],
    ),
    (
        "Politik",
        [
            "pemilu", "pilkada", "dprd", "gubernur", "walikota", "bupati",
            "presiden", "dpr", "parlemen", "koalisi", "pemilih", "suara",
            "kampanye", "partai", "politik",
        ],
    ),
    (
        "Kriminal",
        [
            "pencurian", "pembunuhan", "penganiayaan", "narkoba", "penipuan",
            "korupsi", "otobus", "kecelakaan", "tabrak", "polisi", "tersangka",
            "penjara", "kasus", "peretasan",
        ],
    ),
    (
        "Ekonomi/APBD",
        [
            "apbd", "anggaran", "dana", "rp", "ekonomi", "inflasi", "pajak",
            "umkm", "investasi", "pengangguran", "harga", "subsidi",
        ],
    ),
    (
        "Olahraga",
        [
            "piala", "liga", "pertandingan", "gol", "final", "timnas",
            "olahraga", "juara", "sepak bola",
        ],
    ),
    (
        "Sosial/Budaya",
        [
            "budaya", "festival", "seni", "pendidikan", "sekolah",
            "kesehatan", "rumah sakit", "wisata", "agama", "sosial",
        ],
    ),
]

_KAMUS_KATA_KUNCI = {
    kat: re.compile("|".join(map(re.escape, kws)), re.IGNORECASE)
    for kat, kws in KATA_KUNCI_ISU
}


def klasifikasi_isu(judul: str | None) -> str:
    """Petakan judul berita ke satu kategori isu utama.

    Args:
        judul: Teks judul berita.

    Returns:
        Nama kategori (misal 'Bencana') atau 'Lainnya' bila tidak ada yang cocok.
    """
    if not judul:
        return "Lainnya"
    for kategori, pola in _KAMUS_KATA_KUNCI.items():
        if pola.search(judul):
            return kategori
    return "Lainnya"


def daftar_isu() -> list[str]:
    """Daftar urut seluruh kategori isu yang tersedia."""
    return [kat for kat, _ in KATA_KUNCI_ISU] + ["Lainnya"]


def _ekspresi_sql_isu() -> str:
    """Bangun ekspresi CASE WHEN SQL yang konsisten dengan `klasifikasi_isu`."""
    cabang = []
    for kategori, kata_kunci in KATA_KUNCI_ISU:
        kondisi = " OR ".join(
            f"lower(news_title) LIKE '%{k.lower().replace(chr(39), chr(39) * 2)}%'"
            for k in kata_kunci
        )
        cabang.append(f"WHEN ({kondisi}) THEN '{kategori}'")
    return "CASE " + " ".join(cabang) + " ELSE 'Lainnya' END"


def sumber_parquet(path: str | Path | None = None) -> str:
    """Tentukan URI Parquet: pakai berkas lokal bila ada, selain itu `hf://`.

    Args:
        path: Path lokal atau URI remote (`hf://` / `https://`). Bila None,
            memeriksa `DEFAULT_PARQUET` lalu fallback ke `HF_PARQUET_URL`.

    Returns:
        String path/URI yang siap dibaca `read_parquet(?)` DuckDB.
    """
    if path is None:
        return DEFAULT_PARQUET.as_posix() if DEFAULT_PARQUET.exists() else HF_PARQUET_URL
    if isinstance(path, str) and (
        path.startswith("hf://") or path.startswith("http://") or path.startswith("https://")
    ):
        return path
    p = Path(path)
    return p.as_posix() if p.exists() else HF_PARQUET_URL


def _execute_to_polars(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    params: Sequence | None = None,
) -> pl.DataFrame:
    """Jalankan kueri DuckDB berparameter (`?`) dan kembalikan DataFrame Polars."""
    param_list = list(params) if params is not None else None
    try:
        rel = con.sql(sql, params=param_list) if param_list is not None else con.sql(sql)
        return rel.pl()
    except (TypeError, AttributeError):
        cur = con.execute(sql, param_list) if param_list is not None else con.execute(sql)
        for metode in ("pl", "to_arrow_table", "fetch_arrow_table", "arrow"):
            fn = getattr(cur, metode, None)
            if callable(fn):
                hasil = fn()
                return hasil if isinstance(hasil, pl.DataFrame) else pl.from_arrow(hasil)
    raise RuntimeError("Metode konversi Polars/Arrow tidak tersedia pada koneksi DuckDB.")


def buat_koneksi(sumber: str | Path | None = None) -> duckdb.DuckDBPyConnection:
    """Buka koneksi DuckDB in-memory dan muat kolom ringan dari Parquet/`hf://`.

    Hanya 4 kolom ringan (`news_date`, `news_title`, `news_hostname`, `news_kabkot`)
    yang ditarik dari Parquet, lalu dimaterialisasi satu kali bersama kolom
    `panjang_judul` dan `isu` sehingga kueri filter berikutnya berjalan cepat
    (<100 ms) tanpa membaca ulang dari jaringan maupun memuat `news_text`.

    Args:
        sumber: Path lokal atau URI `hf://` opsional.

    Returns:
        Koneksi DuckDB aktif yang sudah memiliki tabel `berita`.
    """
    uri = sumber_parquet(sumber)
    con = duckdb.connect()
    sql = f"""
        CREATE TABLE berita AS
        WITH dasar AS (
            SELECT
                CAST(news_date AS DATE) AS tanggal,
                news_title,
                news_hostname,
                news_kabkot,
                length(news_title) AS panjang_judul
            FROM read_parquet(?)
            WHERE news_date IS NOT NULL
              AND CAST(news_date AS DATE) BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)
        )
        SELECT *, {_ekspresi_sql_isu()} AS isu
        FROM dasar
    """
    con.execute(sql, [uri, TANGGAL_MIN, TANGGAL_MAX])
    return con


def bangun_filter_sql(
    wilayah: Sequence[str],
    isu: Sequence[str],
    portal: Sequence[str],
    tanggal_awal,
    tanggal_akhir,
) -> tuple[str, list]:
    """Susun klausa WHERE berparameter (`?`) beserta daftar nilainya.

    Args:
        wilayah: Daftar kab/kota terpilih (kosong = semua wilayah).
        isu: Daftar kategori isu terpilih (kosong = semua isu).
        portal: Daftar hostname portal terpilih (kosong = semua portal).
        tanggal_awal: Batas awal rentang tanggal.
        tanggal_akhir: Batas akhir rentang tanggal.

    Returns:
        Pasangan `(where_sql, params)` untuk `con.execute(..., params)`.
    """
    klausa = ["tanggal BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)"]
    params: list = [tanggal_awal, tanggal_akhir]

    if wilayah:
        tanda = ", ".join(["?"] * len(wilayah))
        klausa.append(f"news_kabkot IN ({tanda})")
        params.extend(wilayah)
    if isu:
        tanda = ", ".join(["?"] * len(isu))
        klausa.append(f"isu IN ({tanda})")
        params.extend(isu)
    if portal:
        tanda = ", ".join(["?"] * len(portal))
        klausa.append(f"news_hostname IN ({tanda})")
        params.extend(portal)

    return " AND ".join(klausa), params


def query_kpi(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
) -> pl.DataFrame:
    """Hitung 4 metrik KPI utama dashboard."""
    sql = f"""
        SELECT
            count(*) AS total_artikel,
            round(avg(panjang_judul), 1) AS rata_panjang_judul,
            count(DISTINCT news_hostname) AS jumlah_portal,
            count(DISTINCT news_kabkot) AS jumlah_wilayah
        FROM berita
        WHERE {where}
    """
    return _execute_to_polars(con, sql, params)


def query_tren_temporal(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
    granularitas: str = "harian",
) -> pl.DataFrame:
    """Hitung deret volume artikel berdasarkan granularitas waktu."""
    if granularitas not in _BUCKET_WAKTU:
        raise ValueError(f"Granularitas tidak dikenal: {granularitas}")
    bucket = _BUCKET_WAKTU[granularitas]
    sql = f"""
        SELECT
            date_trunc(?, tanggal) AS periode,
            count(*) AS volume
        FROM berita
        WHERE {where}
        GROUP BY 1
        ORDER BY 1 ASC
    """
    return _execute_to_polars(con, sql, [bucket, *params])


def query_distribusi_isu(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
) -> pl.DataFrame:
    """Hitung jumlah, proporsi (%), dan rata-rata panjang judul per kategori isu."""
    sql = f"""
        WITH hitung AS (
            SELECT
                isu,
                count(*) AS jumlah,
                round(avg(panjang_judul), 1) AS rata_panjang_judul
            FROM berita
            WHERE {where}
            GROUP BY isu
        )
        SELECT
            isu,
            jumlah,
            round(jumlah * 100.0 / NULLIF(sum(jumlah) OVER (), 0), 2) AS persen,
            rata_panjang_judul
        FROM hitung
        ORDER BY jumlah DESC
    """
    return _execute_to_polars(con, sql, params)


def query_top_wilayah(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
    batas: int = 20,
) -> pl.DataFrame:
    """Ambil N kabupaten/kota dengan jumlah pemberitaan terbanyak."""
    sql = f"""
        SELECT
            news_kabkot AS wilayah,
            count(*) AS jumlah
        FROM berita
        WHERE {where} AND news_kabkot IS NOT NULL
        GROUP BY news_kabkot
        ORDER BY jumlah DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, [*params, int(batas)])


def query_pareto_portal(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
    batas: int = 20,
) -> pl.DataFrame:
    """Hitung kurva Pareto (jumlah, %, % kumulatif) untuk N portal teratas."""
    sql = f"""
        WITH hitung AS (
            SELECT
                news_hostname AS portal,
                count(*) AS jumlah
            FROM berita
            WHERE {where} AND news_hostname IS NOT NULL
            GROUP BY news_hostname
            ORDER BY jumlah DESC
            LIMIT ?
        )
        SELECT
            portal,
            jumlah,
            round(jumlah * 100.0 / NULLIF(sum(jumlah) OVER (), 0), 2) AS persen,
            round(
                sum(jumlah) OVER (
                    ORDER BY jumlah DESC
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                ) * 100.0 / NULLIF(sum(jumlah) OVER (), 0),
                2
            ) AS persen_kumulatif
        FROM hitung
        ORDER BY jumlah DESC
    """
    return _execute_to_polars(con, sql, [*params, int(batas)])


def query_sampel_artikel(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence,
    batas: int = 1000,
) -> pl.DataFrame:
    """Ambil sampel artikel dengan judul terpanjang pada filter aktif."""
    sql = f"""
        SELECT
            tanggal,
            news_title AS judul,
            news_hostname AS portal,
            news_kabkot AS wilayah,
            isu,
            panjang_judul
        FROM berita
        WHERE {where}
        ORDER BY panjang_judul DESC, tanggal DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, [*params, int(batas)])


def ambil_ringkasan_dashboard(
    con: duckdb.DuckDBPyConnection,
    wilayah: Sequence[str],
    isu: Sequence[str],
    portal: Sequence[str],
    tanggal_awal,
    tanggal_akhir,
    granularitas: str = "harian",
) -> dict[str, pl.DataFrame]:
    """Hitung seluruh ringkasan agregat dashboard untuk satu kombinasi filter."""
    where, params = bangun_filter_sql(wilayah, isu, portal, tanggal_awal, tanggal_akhir)
    return {
        "kpi": query_kpi(con, where, params),
        "tren": query_tren_temporal(con, where, params, granularitas),
        "per_isu": query_distribusi_isu(con, where, params),
        "top_wilayah": query_top_wilayah(con, where, params, batas=20),
        "pareto_portal": query_pareto_portal(con, where, params, batas=20),
        "sampel": query_sampel_artikel(con, where, params, batas=1000),
    }


def ambil_daftar_isu(con: duckdb.DuckDBPyConnection | None = None, batas: int = 50) -> list[str]:
    """Ambil daftar kategori isu untuk filter sidebar."""
    del con, batas
    return daftar_isu()


def ambil_daftar_wilayah(con: duckdb.DuckDBPyConnection, batas: int = 50) -> list[str]:
    """Ambil daftar kab/kota terpopuler untuk filter sidebar."""
    sql = """
        SELECT news_kabkot
        FROM berita
        WHERE news_kabkot IS NOT NULL
        GROUP BY news_kabkot
        ORDER BY count(*) DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, [int(batas)])["news_kabkot"].to_list()


def ambil_daftar_portal(con: duckdb.DuckDBPyConnection, batas: int = 20) -> list[str]:
    """Ambil daftar portal penerbit terpopuler untuk filter sidebar."""
    sql = """
        SELECT news_hostname
        FROM berita
        WHERE news_hostname IS NOT NULL
        GROUP BY news_hostname
        ORDER BY count(*) DESC
        LIMIT ?
    """
    return _execute_to_polars(con, sql, [int(batas)])["news_hostname"].to_list()


def ambil_rentang_tanggal(con: duckdb.DuckDBPyConnection) -> tuple:
    """Ambil pasangan `(tanggal_awal, tanggal_akhir)` yang tersedia pada tabel `berita`."""
    hasil = _execute_to_polars(
        con,
        "SELECT min(tanggal) AS awal, max(tanggal) AS akhir FROM berita",
    )
    return hasil["awal"][0], hasil["akhir"][0]


def hitung_moving_average_polars(
    df: pl.DataFrame,
    col_name: str = "volume",
    window_size: int = 7,
) -> pl.DataFrame:
    """Hitung rata-rata bergerak (moving average) dengan Polars Expressions.

    Args:
        df: DataFrame input terurut waktu.
        col_name: Kolom numerik target.
        window_size: Ukuran jendela geser.

    Returns:
        DataFrame dengan kolom tambahan `ma_{window_size}`.
    """
    return df.with_columns(
        pl.col(col_name)
        .rolling_mean(window_size=window_size, min_samples=1)
        .round(1)
        .alias(f"ma_{window_size}")
    )
