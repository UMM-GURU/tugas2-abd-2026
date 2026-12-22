# Panduan Dataset — Tugas 2 (Data Product)

Folder ini menampung dokumentasi dan lokasi dataset lokal yang dipakai dashboard analitik isu nasional Indonesia.

> **PENTING:** Berkas Parquet olahan berukuran **542,4 MB** dan **tidak** di-commit ke repositori Git (lihat `.gitignore`). Saat aplikasi berjalan di Streamlit Community Cloud atau Docker, DuckDB membaca langsung dari HuggingFace Datasets lewat protokol `hf://` dengan *Parquet column pruning* (hanya menarik kolom ringan, bukan `news_text` 500 MB) sehingga hemat memori dan cepat.

---

## Informasi Dataset

| Parameter | Nilai |
|-----------|-------|
| **Nama Dataset** | Indonesian Political News — Berita Politik & Bencana Indonesia 2024–2026 |
| **Sumber Data Asli** | [ardimardiana/indonesian-political-news-clean](https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean) (revisi terkunci) |
| **Dataset Olahan (HuggingFace Datasets)** | [althof/tugas2-data](https://huggingface.co/datasets/althof/tugas2-data) |
| **URI Langsung DuckDB** | `hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet` |
| **Berkas Lokal (opsional dev)** | `data/processed/berita_politik_640rb.parquet` |
| **Ukuran File** | **542.417.137 byte (±542,4 MB)** — memenuhi syarat >500 MB |
| **Jumlah Baris** | **640.000 baris** (**622.433** valid pada rentang 2024–2026; **622.273** pada rentang default 2025–2026) |
| **Format File** | Apache Parquet (kompresi ZSTD) |
| **Rentang Waktu Valid** | 2 Jan 2024 – 31 Des 2026 (tanggal rusak di luar 2024–2026 disaring) |
| **Cakupan** | 4.959 portal berita · 1.003 kabupaten/kota |

Dataset ini adalah hasil pipeline Tugas 1 (`tugas1-abd-2026`) yang dipublikasikan ulang sebagai Parquet olahan publik di HuggingFace Datasets untuk Tugas 2.

---

## Instruksi Pengunduhan & Akses Data

### A. Langsung dari HuggingFace Datasets via DuckDB `hf://` (dipakai saat deploy)

Tidak perlu mengunduh berkas 542 MB secara manual. `src/queries.py::buat_koneksi()` otomatis membaca berkas lokal bila tersedia, atau langsung membaca remote dari HuggingFace Datasets:

```python
import duckdb

URL = "hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet"
con = duckdb.connect()
con.execute(
    """
    SELECT CAST(news_date AS DATE) AS tanggal, news_title, news_hostname, news_kabkot
    FROM read_parquet(?)
    LIMIT 10
    """,
    [URL],
).pl()
```

### B. Membangun Ulang Parquet Lokal dari Sumber Asli (opsional)

```bash
python src/download_dataset.py     # unduh 9 shard mentah + susun Parquet bersih (±542 MB)
```

### C. Unduh Langsung Parquet Olahan via `curl`

```bash
curl -L -o data/processed/berita_politik_640rb.parquet \
  https://huggingface.co/datasets/althof/tugas2-data/resolve/main/berita_politik_640rb.parquet
```

---

## Skema Struktur Kolom Data

### Kolom Fisik Parquet (`berita_politik_640rb.parquet`, 10 kolom)

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `id` | Utf8 / Int | ID artikel dari dataset sumber |
| `news_title` | Utf8 | Judul artikel — dasar klasifikasi isu & metrik panjang judul |
| `news_source` | Utf8 | Nama portal berita penerbit |
| `news_author` | Utf8 | Nama penulis/redaksi (banyak bernilai null/kosong, tidak dipakai untuk profiling individu) |
| `news_hostname` | Utf8 | Domain portal penerbit — dimensi **Portal** |
| `news_date` | Timestamp / Utf8 | Tanggal terbit — dimensi **Waktu** (disaring ke 2024–2026) |
| `news_text` | Utf8 | Isi teks artikel (±500 MB; sengaja tidak ditarik saat runtime dashboard untuk menghemat RAM) |
| `news_tags` | List(Utf8) | Tag asli artikel dari portal |
| `news_kabkot` | Utf8 | Kota/kabupaten pemberitaan — dimensi **Wilayah** |
| `news_intent` | Utf8 | **Rusak** (638.656 nilai unik string JSON bertingkat) — **tidak dipakai** |

### Kolom Turunan di DuckDB (`src/queries.py`)

| Nama Kolom | Tipe Data | Deskripsi |
|------------|:---------:|-----------|
| `tanggal` | Date | Hasil `CAST(news_date AS DATE)` dalam rentang wajar `2024-01-01` s.d. `2026-12-31` |
| `panjang_judul` | Integer | Panjang karakter `news_title` (`length(news_title)`) |
| `isu` | Utf8 | Kategori hasil *keyword matching* judul: `Bencana`, `Politik`, `Kriminal`, `Ekonomi/APBD`, `Olahraga`, `Sosial/Budaya`, `Lainnya` |

> **Catatan kualitas data:** Kolom `news_intent` pada sumber asli rusak sehingga tidak digunakan. Klasifikasi isu dibangun ulang secara transparan dan deterministik pada `src/queries.py` (dan diuji unit test di `tests/test_queries.py`).
