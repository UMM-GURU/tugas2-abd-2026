# Dokumentasi Dataset

## Informasi Umum

- **Nama Dataset:** Indonesian News Datasets
- **Sumber Publik:** [HuggingFace — iqballx/indonesian_news_datasets (`data.csv`)](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv)
- **Ukuran File:** 1,99 GB
- **Format Awal:** CSV (`data.csv`)

## Skema Kolom Dataset

<<<<<<< HEAD
> **Data teks:** boleh jika setiap baris memiliki kolom waktu dan kategori/wilayah. Hasil NLP disimpan sebagai kolom baru dalam Parquet (lihat README utama, bagian Jenis Data).

## Informasi Dataset Kelompok

- **Nama Dataset:** Indonesian News Datasets (`iqballx/indonesian_news_datasets`)
- **Sumber Data:** https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv
- **Ukuran File Mentah:** 738 MB (`data.csv`, bagian dari repositori dataset total 1,99 GB)
- **Jumlah Baris:** ~212.000+ artikel berita (memenuhi syarat skala besar karena ukuran file mentah >500 MB)
- **Format File:** CSV (`data.csv`) dikonversi menjadi Parquet terkompresi (`data/indonesian_news_clean.parquet`)

---

## Instruksi Pengunduhan & Penyiapan Data

Gunakan perintah berikut untuk mengunduh file `data.csv` secara otomatis dan mengonversinya menjadi file Parquet bersih (mengecualikan kolom berat `embedding` dan `image`, serta menambahkan kolom fitur ekstraksi baru `kanal` dan `jumlah_kata` untuk analisis di Streamlit):

```bash
# 1. Unduh dataset mentah data.csv (738 MB) dari HuggingFace
curl -L -o data/data.csv "[https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv)"

# 2. Konversi CSV ke Parquet terkompresi + ekstraksi fitur teks menggunakan DuckDB
python -c "
import duckdb
duckdb.sql('''
    COPY (
        SELECT
            CAST(id AS BIGINT) AS id,
            TRIM(source) AS source,
            title,
            url,
            COALESCE(NULLIF(regexp_extract(url, 'https?://([^./]+)\.', 1), ''), 'umum') AS kanal,
            content,
            summary,
            TRY_CAST(date AS TIMESTAMP) AS date,
            TRY_CAST(created_at AS TIMESTAMP) AS created_at,
            TRY_CAST(updated_at AS TIMESTAMP) AS updated_at,
            array_length(string_split(TRIM(COALESCE(content, '')), ' ')) AS jumlah_kata
        FROM read_csv_auto('data/data.csv', ignore_errors=true)
        WHERE title IS NOT NULL
    ) TO 'data/indonesian_news_clean.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
''')
"
=======
| Nama Kolom   | Tipe Data   | Keterangan                                                                        |
| :----------- | :---------- | :-------------------------------------------------------------------------------- |
| `id`         | `INT64`     | Identitas unik setiap artikel berita                                              |
| `source`     | `VARCHAR`   | Nama portal media penerbit berita (contoh: `tempo`, dll.)                         |
| `title`      | `VARCHAR`   | Judul artikel berita                                                              |
| `image`      | `VARCHAR`   | Tautan URL gambar utama artikel                                                   |
| `url`        | `VARCHAR`   | Tautan sumber artikel asli (digunakan untuk ekstraksi kanal/rubrik)               |
| `content`    | `VARCHAR`   | Teks lengkap isi berita                                                           |
| `date`       | `TIMESTAMP` | Tanggal dan waktu publikasi artikel                                               |
| `embedding`  | `VARCHAR`   | Representasi vektor embedding teks _(dikecualikan saat preprocessing ke Parquet)_ |
| `created_at` | `TIMESTAMP` | Waktu pencatatan data pertama kali                                                |
| `updated_at` | `TIMESTAMP` | Waktu pembaruan terakhir data                                                     |
| `summary`    | `VARCHAR`   | Ringkasan artikel berita                                                          |

## Cara Mengunduh & Preprocessing Dataset

File `data.csv` (1,99 GB) dan file hasil konversi `.parquet` tidak di-commit ke GitHub (diabaikan melalui `.gitignore`). Gunakan perintah berikut untuk mengunduh langsung file `data.csv` dan mengonversinya ke Parquet bersih menggunakan DuckDB:

```bash
# 1. Unduh file data.csv langsung dari HuggingFace
curl -L "[https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv)" -o data/data.csv
>>>>>>> 3bf3b3bd08439ebb7006d3255d7dc8703cbf0ef5
```

```python
# 2. Konversi CSV ke Parquet bersih tanpa kolom embedding agar hemat RAM
import duckdb

<<<<<<< HEAD
## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `id` | Int64 | Identitas unik setiap artikel berita |
| `source` | Utf8 | Nama portal media penerbit berita (kategori sumber media) |
| `title` | Utf8 | Judul artikel berita |
| `url` | Utf8 | Tautan sumber artikel asli |
| `kanal` | Utf8 | Kategori rubrik/kanal berita hasil ekstraksi subdomain URL (misal: `nasional`, `bisnis`, `tekno`) |
| `content` | Utf8 | Teks lengkap isi artikel berita |
| `summary` | Utf8 | Ringkasan isi berita |
| `date` | Datetime | Tanggal dan waktu publikasi artikel |
| `created_at` | Datetime | Waktu pencatatan data pertama kali |
| `updated_at` | Datetime | Waktu pembaruan terakhir data |
| `jumlah_kata` | Int64 | Jumlah kata dalam isi artikel hasil ekstraksi fitur teks |
=======
duckdb.sql("""
    COPY (
        SELECT id, source, title, url, content, date, created_at, updated_at, summary
        FROM read_csv_auto('data/data.csv', ignore_errors=true)
    ) TO 'data/indonesian_news_clean.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
""")
```
>>>>>>> 3bf3b3bd08439ebb7006d3255d7dc8703cbf0ef5
