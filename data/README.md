# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

> **Data teks:** boleh jika setiap baris memiliki kolom waktu dan kategori/wilayah. Hasil NLP disimpan sebagai kolom baru dalam Parquet (lihat README utama, bagian Jenis Data).

## Informasi Dataset Kelompok

- **Nama Dataset:** Indonesian News Datasets
- **Sumber Data:** [HuggingFace — iqballx/indonesian_news_datasets (`data.csv`)](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv)
- **Ukuran File Mentah:** 738 MB (dari total 1,99 GB keseluruhan repositori dataset)
- **Jumlah Baris:** ~212.000+ artikel berita (memenuhi syarat skala besar karena ukuran file mentah >500 MB)
- **Format File:** CSV (`data.csv`) dikonversi ke Parquet (`data/indonesian_news_clean.parquet`)

---

## Instruksi Pengunduhan & Penyiapan Data

File `data.csv` (738 MB) dan file hasil konversi `.parquet` tidak di-commit ke GitHub (diabaikan melalui `.gitignore`). Gunakan perintah berikut untuk mengunduh langsung file `data.csv` dan mengonversinya ke Parquet bersih menggunakan DuckDB:

```bash
# 1. Unduh file data.csv langsung dari HuggingFace
curl -L "[https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv](https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv)" -o data/data.csv
```

```python
# 2. Konversi CSV ke Parquet bersih tanpa kolom embedding agar hemat RAM
import duckdb

duckdb.sql("""
    COPY (
        SELECT
            id,
            source,
            title,
            url,
            COALESCE(NULLIF(regexp_extract(url, 'https?://([^./]+)\.', 1), ''), 'umum') AS kanal,
            content,
            date,
            created_at,
            updated_at,
            summary,
            array_length(string_split(TRIM(COALESCE(content, '')), ' ')) AS jumlah_kata
        FROM read_csv_auto('data/data.csv', ignore_errors=true)
    ) TO 'data/indonesian_news_clean.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
""")
```

---

## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `id` | `INT64` | Identitas unik setiap artikel berita |
| `source` | `VARCHAR` | Nama portal media penerbit berita (contoh: `tempo`, dll.) |
| `title` | `VARCHAR` | Judul artikel berita |
| `image` | `VARCHAR` | Tautan URL gambar utama artikel *(dikecualikan saat preprocessing ke Parquet)* |
| `url` | `VARCHAR` | Tautan sumber artikel asli (digunakan untuk ekstraksi kanal/rubrik) |
| `kanal` | `VARCHAR` | Kategori rubrik/kanal berita hasil ekstraksi subdomain URL *(kolom hasil ekstraksi baru di Parquet)* |
| `content` | `VARCHAR` | Teks lengkap isi berita |
| `date` | `TIMESTAMP` | Tanggal dan waktu publikasi artikel |
| `embedding` | `VARCHAR` | Representasi vektor embedding teks *(dikecualikan saat preprocessing ke Parquet)* |
| `created_at` | `TIMESTAMP` | Waktu pencatatan data pertama kali |
| `updated_at` | `TIMESTAMP` | Waktu pembaruan terakhir data |
| `summary` | `VARCHAR` | Ringkasan artikel berita |
| `jumlah_kata` | `INT64` | Jumlah kata dalam isi artikel *(kolom hasil ekstraksi baru di Parquet)* |