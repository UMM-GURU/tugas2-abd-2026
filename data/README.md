# Panduan Dataset — Tugas 2 (Data Product)

Folder ini menampung dataset yang dipakai dashboard analitik isu nasional.

> **PENTING:** Parquet bersih berukuran ±542 MB dan **tidak** ikut repository (lihat `.gitignore`). File diunduh otomatis saat runtime dari Hugging Face Datasets publik, lalu di-cache oleh `huggingface_hub`.

---

## Informasi Dataset

| Parameter | Nilai |
|-----------|-------|
| **Nama Dataset** | Indonesian Political News — Berita Politik & Bencana Indonesia 2024–2026 |
| **Sumber Data** | [ardimardiana/indonesian-political-news-clean](https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean) (Hugging Face Datasets) |
| **Mirror bersih (dipakai dashboard)** | [althof/tugas2-data](https://huggingface.co/datasets/althof/tugas2-data) |
| **Berkas bersih** | `data/processed/berita_politik_640rb.parquet` |
| **Ukuran File** | **542.417.137 byte (542 MB)** — memenuhi syarat >500 MB |
| **Jumlah Baris** | **640.000** baris (622.433 valid setelah filter tanggal 2024–2026) |
| **Format File** | Parquet (kompresi ZSTD) |
| **Rentang Waktu** | 1 Jan 2024 – 31 Des 2026 (tanggal rusak di luar rentang dibuang) |
| **Cakupan** | 4.959 portal berita · 1.003 kab/kota |

Dataset ini adalah hasil pembersihan Tugas 1 (`tugas1-abd-2026`) dan dipakai ulang di Tugas 2.

---

## Instruksi Pengunduhan & Penyiapan Data

**A. Otomatis saat runtime** (dipakai di Streamlit Community Cloud):

`src/pipeline.py::_pastikan_parquet()` mengecek keberadaan file lokal; bila tidak ada, file diunduh dari Hugging Face Datasets:

```python
from huggingface_hub import hf_hub_download
hf_hub_download(repo_id="althof/tugas2-data",
                filename="berita_politik_640rb.parquet",
                repo_type="dataset")
```

**B. Manual / membangun ulang dari sumber asli:**

```bash
python src/download_dataset.py     # unduh sumber + susun Parquet bersih (±542 MB, sekali saja)
```

**C. Unduh langsung via curl:**

```bash
curl -L -o data/processed/berita_politik_640rb.parquet \
  https://huggingface.co/datasets/althof/tugas2-data/resolve/main/berita_politik_640rb.parquet
```

---

## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `news_id` | Utf8 | ID unik artikel dari portal sumber |
| `news_title` | Utf8 | Judul artikel — dasar klasifikasi isu (keyword matching) |
| `news_source` | Utf8 | Nama portal berita penerbit |
| `news_hostname` | Utf8 | Domain portal (dimensi "portal") |
| `news_date` | Datetime | Tanggal terbit — dimensi waktu utama |
| `news_text` | Utf8 | Isi artikel bersih |
| `news_tags` | List(Utf8) | Tag asli artikel dari portal |
| `news_kabkot` | Utf8 | Kota/kabupaten pemberitaan — dimensi wilayah |
| `news_intent` | Utf8 | **Rusak** (638.656 nilai unik string JSON bertingkat) — tidak dipakai |
| `isu` | Utf8 | Kategori turunan: Bencana / Politik / Kriminal / Ekonomi-APBD / Olahraga / Sosial-Budaya / Lainnya |

> **Catatan kualitas data:** kolom `news_intent` dari sumber asli tidak dapat dipakai sebagai kategori, sehingga kategori isu dibangun sendiri di `src/pipeline.py` melalui pencocokan kata kunci pada `news_title` (6 kategori + `Lainnya`). Kolom `isu` adalah kolom virtual pada VIEW DuckDB, bukan kolom fisik Parquet.
