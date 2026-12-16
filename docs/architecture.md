# Dokumen Arsitektur & Overview Produk Data (Final)

**Mata Kuliah:** Analisis Big Data
**Nama:** Muhammad Althof Taqiyyuddin (202310370311023)
**Topik / Judul Produk Data:** Dashboard Analitik Isu Nasional Indonesia (Berita Politik & Bencana)

---

## 1. Tujuan & Problem Statement

### 1.1 Latar Belakang

Setiap hari ribuan artikel berita nasional terbit di ribuan portal Indonesia,
membahas isu politik, pemerintahan, hingga bencana alam. Volume ini jauh melampaui
kemampuan pembaca biasa untuk mengikuti. Informasi penting — misal lonjakan
pemberitaan bencana di satu kota, atau dominasi satu isu pada periode tertentu —
terkubur di bawah banjir artikel lain dan hanya bisa ditemukan jika seseorang
membuka portal satu per satu secara manual.

### 1.2 Tujuan Produk Data

Membangun **dashboard interaktif** yang menyajikan potret pemberitaan nasional dari
640.000 artikel (542 MB) sehingga pengguna dapat memotong data dari berbagai sudut —
waktu, wilayah, jenis isu, portal — tanpa menulis kueri sendiri. Secara spesifik,
dashboard menjawab tiga pertanyaan:

1. **Kapan** volume pemberitaan naik/turun, dan kapan terjadi lonjakan nyata (bukan
   sekadar kebisingan harian)?
2. **Apa** komposisi jenis isu (politik vs bencana vs lainnya) dan portal mana yang
   paling dominan (kurva Pareto)?
3. **Di mana** wilayah (kab/kota) yang paling banyak diberitakan?

### 1.3 Target Pengguna

- **Analis media & peneliti komunikasi** — melihat pola pemberitaan antarwilayah/portal.
- **Jurnalis & redaksi** — mengetahui isu yang sedang naik daun di daerah tertentu.
- **Pemangku kebijakan daerah** — memantau seberapa sering wilayahnya diberitakan.
- **Mahasiswa & masyarakat umum** — menjelajahi lanskap berita nasional secara mandiri.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Indonesian Political News Clean |
| **Sumber Resmi** | <https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean> |
| **Revisi** | Revisi dipatok (pinned) agar isi data tidak berubah sewaktu-waktu |
| **Format Bersih** | Parquet (ZSTD) — `data/processed/berita_politik_640rb.parquet` |
| **Ukuran Data** | ± **542 MB**, **640.000 baris** (memenuhi syarat >500 MB) |
| **Baris Valid** | 622.433 setelah filter `news_date` 2024–2026 |
| **Dimensi Temporal** | `news_date` (rentang 2024 – 2026, sudah dibersihkan) |
| **Kolom Kunci** | `news_title`, `news_source`, `news_hostname`, `news_date`, `news_text`, `news_tags`, `news_kabkot` |

Kolom `news_kabkot` dipakai sebagai **dimensi wilayah**, `news_hostname` / `news_source`
sebagai **portal penerbit**, `news_date` sebagai **dimensi temporal**, dan `news_text`
sebagai sumber metrik panjang artikel.

> **Catatan penting soal `news_intent`:** kolom ini **tidak dipakai** sebagai kategori
> isu. Hasil inspeksi menunjukkan nilainya sangat kotor — hampir seluruh 640.000 baris
> berupa **string JSON bertingkat dan rusak** (638.656 nilai unik, tidak dapat di-parse
> sebagai kategori bersih). Memakainya akan menghasilkan kategori sampah.
>
> Sebagai gantinya, **kategori isu dibangun sendiri dari judul berita** melalui
> pencocokan kata kunci (keyword matching) pada `news_title`, dipetakan ke 6 kategori:
> `Bencana`, `Politik`, `Kriminal`, `Ekonomi/APBD`, `Olahraga`, `Sosial/Budaya`, `Lainnya`.
> Pendekatan ini transparan dan dapat direproduksi.

Dataset ini sama dengan yang dipakai pada Tugas 1 (`tugas1-abd-2026`); hasil pembersihan
Tugas 1 menjadi input dashboard Tugas 2. Dataset bersih juga dipublikasikan sebagai
[althof/tugas2-data](https://huggingface.co/datasets/althof/tugas2-data) agar dapat
diunduh otomatis saat deployment (lihat §3.4).

---

## 3. Diagram Arsitektur Data & Aliran Informasi

### 3.1 Arsitektur Lapisan

```text
┌─────────────────────────────────────────────────────────────────┐
│  LAPISAN DATA                                                   │
│  Parquet 640rb baris / 542MB                                    │
│  • Lokal dev : data/processed/berita_politik_640rb.parquet      │
│  • Deploy    : HuggingFace Datasets althof/tugas2-data          │
└────────────────────────────────┬────────────────────────────────┘
                                 │ DuckDB read_parquet (lazy)
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│  LAPISAN ANALITIK — DuckDB In-Process (tidak perlu server DB)   │
│  VIEW `berita` + agregasi SQL + filter berparameter             │
└────────────────────────────────┬────────────────────────────────┘
                                 │ DataFrame Polars (ringkasan kecil)
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│  LAPISAN CACHE — Streamlit @st.cache_resource / @st.cache_data  │
└────────────────────────────────┬────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│  LAPISAN UI — Streamlit                                          │
│  Sidebar filter (form) → 4 KPI + 4 Tab → Plotly + unduh CSV      │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
                 HuggingFace Spaces (SDK Streamlit, live web app)
```

### 3.2 Aliran Data Ringkas

```mermaid
flowchart TD
    A[Parquet 640rb / 542MB<br/>lokal atau HuggingFace Datasets] -->|DuckDB read_parquet| B[DuckDB In-Process Engine]
    B -->|VIEW + filter berparameter| C[Agregasi SQL: KPI, tren, distribusi, Pareto]
    C -->|DataFrame Polars kecil| D[Streamlit Cache Layer]
    D --> E[UI Streamlit: sidebar filter + 4 KPI + 5 tab]
    E --> F[Plotly Charts + unduh CSV]
    F --> G[Streamlit Community Cloud<br/>auto-deploy dari GitHub, live]
```

### 3.3 Pembentukan Kolom Turunan `isu`

Kolom kategori isu **tidak** berasal dari `news_intent` (rusak). Ia dihasilkan pada
langkah pembersihan (Tugas 1): setiap artikel dicocokkan dengan daftar kata kunci pada
`news_title` dan dipetakan ke topik utama. Hasilnya kolom `isu` bersih berjumlah sedikit
nilai — cocok untuk `multiselect` dan agregasi.

### 3.4 Mekanisme Data Saat Deployment

Berkas Parquet 542 MB **tidak ikut** repository Git (di-gitignore agar repo tetap
ringan). Mekanisme penyediaan data:

- **Lokal (dev):** jalankan `python src/download_dataset.py` sekali untuk mengunduh
  dan menyusun Parquet bersih ke `data/processed/`.
- **HuggingFace Spaces (deploy):** saat aplikasi pertama berjalan, fungsi
  `pipeline.py::_pastikan_parquet()` memeriksa keberadaan file lokal. Jika absen,
  Parquet diunduh otomatis dari dataset publik `althof/tugas2-data` melalui
  `huggingface_hub.hf_hub_download` (tanpa token, dataset publik), lalu di-cache.

---

## 4. Cara Menjalankan Aplikasi

### 4.1 Menjalankan Lokal (Python)

```bash
# 1. Pasang dependensi
pip install -r requirements.txt

# 2. (Sekali saja) unduh + susun Parquet bersih, 542 MB
python src/download_dataset.py

# 3. Jalankan dashboard
streamlit run app.py
```

Buka `http://localhost:8501` pada browser.

> Catatan: jika `data/processed/berita_politik_640rb.parquet` sudah ada, langkah 2
> dapat dilewati. Jika file lokal tidak ada, `app.py` akan mengunduhnya otomatis
> dari HuggingFace Datasets saat pertama jalan.

### 4.2 Deployment ke HuggingFace Spaces

Langkah demi langkah tersedia di [`PANDUAN_DEPLOY.md`](../PANDUAN_DEPLOY.md).
Ringkas: buat Space baru dengan SDK **Streamlit**, hubungkan repo GitHub ini, dan
Space otomatis menjalankan `app.py` pada port 8501.

### 4.3 Kebutuhan Sistem

| Kebutuhan | Nilai |
|-----------|-------|
| Python | 3.10+ |
| RAM | Cukup untuk hasil agregat + sampel (bukan 640rb baris mentah); Space punya ~16 GB |
| Disk/Storage | ± 600 MB untuk Parquet bersih (di-cache setelah unduhan pertama) |

---

## 5. Strategi Pemrosesan Data & Caching

### 5.1 Peran DuckDB (SQL Engine)

- Parquet **tidak** dimuat penuh ke RAM. DuckDB membaca file lewat `read_parquet()`
  dan hanya menarik kolom + *row group* yang dibutuhkan tiap kueri. Satu koneksi
  in-memory dibungkus `VIEW` di atas Parquet.
- Operasi berat yang didelegasikan ke DuckDB:
  - `COUNT(*)`, `AVG`, `MEDIAN` untuk KPI kartu metrik.
  - `date_trunc('day'|'week'|'month', news_date)` untuk agregasi temporal.
  - `GROUP BY` per wilayah / per isu / per portal untuk tab komposisi.
  - Window function `SUM(...) OVER (...)` untuk persentase kumulatif (Pareto portal).
  - Filter berparameter dengan `WHERE ... IN (...)` + `BETWEEN` (nilai di-escape).

### 5.2 Peran Polars (Transformasi Ringan)

- Hasil kueri DuckDB kembali sebagai DataFrame Polars yang **kecil** (ringkasan).
- Polars melakukan transformasi ringan: `rolling_mean(window=7)` untuk MA-7,
  dan pemetaan nomor periode ke label.

### 5.3 Strategi Optimasi Memori & Caching Streamlit

- Koneksi DuckDB disimpan lewat `@st.cache_resource` (dibuat sekali per proses server).
- Hasil kueri di-cache lewat `@st.cache_data` pada fungsi `hitung_dashboard(...)` yang
  menerima seluruh kombinasi filter. Hasil selalu ringkasan (puluhan s.d. ribuan baris),
  **bukan** 640.000 baris mentah.
- `news_text` **tidak pernah** di-`SELECT *`. Kolom teks panjang hanya diambil untuk
  tabel sampel yang dibatasi `LIMIT`.
- `st.form` dipakai di sidebar agar skrip hanya dijalankan ulang saat pengguna menekan
  tombol "Terapkan filter", bukan pada setiap perubahan widget.

---

## 6. Desain Tampilan Dashboard (Fitur UI Implementasi)

Dashboard menampilkan **4 KPI** dan **5 tab**. Semua rencana di bawah **sudah
diimplementasikan** pada `app.py`.

1. **Header — 4 KPI (kartu metrik):**
   - Total artikel terfilter.
   - Rata-rata panjang artikel (karakter).
   - Jumlah portal aktif.
   - Jumlah wilayah (kab/kota) aktif.
2. **Filter Interaktif (Sidebar, dibungkus `st.form`):**
   - `st.multiselect` Wilayah Kab/Kota (dari `news_kabkot`, 50 teratas).
   - `st.multiselect` Jenis Isu (hasil keyword matching dari `news_title`).
   - `st.multiselect` Portal (dari `news_hostname`, 20 teratas).
   - `st.date_input` rentang tanggal (Dari–Sampai).
   - `st.radio` granularitas tren: Harian / Mingguan / Bulanan.
3. **Panel Visualisasi Utama (5 tab):**
   - **Tab 1 — Tren Temporal:** Line chart volume + rata-rata bergerak 7
     (`go.Scatter` + `rangeslider`).
   - **Tab 2 — Distribusi & Komposisi:** Bar chart per jenis isu, pie chart proporsi,
     dan kurva Pareto 20 portal teratas (dengan persentase kumulatif).
   - **Tab 3 — Peta Wilayah:** Horizontal bar 20 kab/kota teratas (`news_kabkot`)
     berdasarkan jumlah artikel.
   - **Tab 4 — Analitik Lanjutan:** peramalan volume harian 7 hari ke depan pada blok
     data terpadat (regresi lag-1/lag-7/rata-rata-7, split kronologis 80/20) beserta
     RMSE/MAE/sMAPE; deteksi anomali Isolation Forest 2 fitur (`volume`, `z` robust
     median-7/MAD) dengan metrik Precision/Recall/F1, scatter volume vs titik anomali,
     dan tabel `tanggal/volume/z_score` di dalam expander.
   - **Tab 5 — Tabel Data:** 1.000 artikel dengan teks terpanjang pada kombinasi filter
     aktif, lengkap tombol unduh CSV.

> **Catatan desain:** kolom provinsi tidak tersedia secara eksplisit pada dataset,
> sehingga dimensi wilayah memakai kab/kota langsung. Box plot panjang artikel per isu
> (deteksi pencilan) sempat direncanakan pada Phase 1 namun **tidak diimplementasikan**
> agar dashboard fokus pada tiga pertanyaan analitik utama (§1.2).

---

## 7. Tanggung Jawab

Tugas ini dikerjakan secara **individu**, sehingga seluruh tanggung jawab berada pada:

| Anggota | Tanggung Jawab |
|---------|----------------|
| Muhammad Althof Taqiyyuddin | Desain arsitektur, pipeline ekstraksi & pembersihan data, kueri analitik DuckDB, transformasi Polars, antarmuka Streamlit, visualisasi Plotly, dan deployment ke HuggingFace Spaces |
