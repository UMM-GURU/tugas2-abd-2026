# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Reva Trisdianto (202310370311323), Nabila Aurellya Putri (202310370311303), & Imam Prayuda (202310370311114)  
**Topik / Judul Produk Data:** Dashboard Analitik Tren Pemberitaan & Media Massa Nasional Indonesia  

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah
Volume pemberitaan digital di media massa nasional Indonesia tumbuh sangat masif setiap harinya dengan ratusan ribu hingga jutaan artikel yang tersebar di berbagai portal berita daring. Pembacaan secara manual tidak memungkinkan untuk memetakan pergeseran isu publik, membandingkan intensitas liputan antar-portal media, maupun mendeteksi lonjakan pemberitaan ekstrem (*breaking news spikes*) pada periode tertentu. Oleh karena itu, diperlukan produk data interaktif yang mampu mengolah dataset berita berskala besar (`data.csv` berukuran 738 MB) secara cepat sehingga pola informasi dan dinamika media dapat dieksplorasi secara visual dan terukur.

### 1.2 Target Pengguna (Target Audience)
- **Analis Media & Humas (PR Specialist):** Memantau eksposur pemberitaan lintas portal media (`source`) dan mengukur tren volume publikasi harian maupun bulanan.
- **Peneliti Sosial & Kebijakan Publik:** Mengidentifikasi lonjakan topik atau siklus perhatian publik terhadap isu nasional tertentu berdasarkan lini masa pemberitaan.
- **Jurnalis & Editor Media:** Mengevaluasi karakteristik panjang artikel, pola waktu publikasi, serta perbandingan fokus rubrik antar-media.

### 1.3 Nilai Tambah & Wawasan Utama
- **Pemetaan Siklus Pemberitaan:** Mengidentifikasi jam dan hari puncak publikasi berita serta tren pergerakan volume artikel dari waktu ke waktu (*moving average*).
- **Komparasi Antar-Sumber Media:** Membandingkan produktivitas publikasi, distribusi panjang konten, dan fokus kanal (ekstraksi subdomain `url`) antar-portal berita (`source`).
- **Deteksi Lonjakan Anomali:** Menemukan tanggal-tanggal dengan volume pemberitaan di luar kewajaran (*outlier*) sebagai indikator terjadinya peristiwa besar nasional.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Indonesian News Datasets (`iqballx/indonesian_news_datasets`) |
| **Sumber Resmi** | https://huggingface.co/datasets/iqballx/indonesian_news_datasets/blob/main/data.csv |
| **Format Awal** | CSV (`data.csv`) |
| **Ukuran Data** | 738 MB pada file utama `data.csv` (dari total 1,99 GB repositori dataset; memenuhi syarat skala besar >500 MB) |
| **Dimensi Waktu / Temporal** | Multi-tahun (mencakup data historis publikasi berita hingga Maret 2023 dengan stempel waktu presisi per detik pada kolom `date`, `created_at`, dan `updated_at`) |
| **Fitur / Kolom Kunci** | `id` (int64), `source` (portal media), `title` (judul berita), `image` (URL gambar), `url` (tautan artikel & indikator rubrik), `content` (isi artikel), `date` (waktu publikasi), `summary` (ringkasan), `created_at`, `updated_at` |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

Gambarkan alur bagaimana data mengalir dari disk mentah hingga ke antarmuka pengguna:

```mermaid
flowchart TD
    A[Dataset Mentah 738 MB data.csv] --> B[DuckDB In-Process Analytics Engine]
    B -->|Filter & Agregasi Cepat| C[Polars LazyFrame Transformation]
    C -->|Hasil Ringkas Terstruktur| D[Streamlit Caching Layer @st.cache_data]
    D --> E[Interactive UI Controls: Sidebar Widgets & Date Pickers]
    E --> F[Plotly Express / Altair Charts]
    F --> G[Streamlit Community Cloud Live Web App]
    H[HuggingFace Datasets: Parquet hasil olahan] -.->|read_parquet hf://| B
```

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- **Pembacaan & Konversi ke Parquet Teroptimasi:** DuckDB membaca file mentah `data.csv` (738 MB) melalui `read_csv_auto()` dan memproyeksikan kolom analitik (mengecualikan kolom vektor `embedding` dan `image` yang berat), lalu menyimpannya sebagai file Parquet terkompresi di HuggingFace Datasets agar dapat diakses langsung via protokol `hf://` menggunakan `read_parquet()`.
- **Operasi Analitik Berat:** Mendelegasikan kalkulasi statistik deskriptif (`SUMMARIZE`), agregasi jumlah artikel berdasarkan `source` dan rentang tanggal, perhitungan panjang karakter/kata artikel, serta *window function* (`LAG` dan *running total*) langsung di dalam mesin SQL DuckDB sebelum dikirim ke lapisan Python.

### 4.2 Peran Polars (Transformasi Data)
- **Ekstraksi Fitur & Pembersihan:** Menggunakan `Polars LazyFrame` untuk mengekstrak nama rubrik/kanal berita dari struktur `url` (misalnya `nasional.tempo.co`), melakukan standarisasi format *timestamp* pada kolom `date`, menghitung jumlah kata (`word_count`), serta membersihkan baris duplikat atau kosong.
- **Transformasi Deret Waktu:** Menghitung fitur *moving average* (rata-rata bergerak 7 harian dan 30 harian) serta perubahan persentase volume berita harian secara *multithreaded* dan hemat memori.

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- **Caching Kueri & Koneksi:** Menggunakan dekorator `@st.cache_resource` untuk menjaga koneksi DuckDB tetap persisten dan `@st.cache_data` pada setiap fungsi kueri agregasi berbasis parameter filter (portal media, rentang tanggal, kata kunci), sehingga perubahan filter di UI tidak memicu pembacaan ulang file jarak jauh.
- **Manajemen Batas RAM ~1 GB Streamlit Community Cloud:** Karena batas memori gratis Streamlit Community Cloud sekitar 1 GB, aplikasi tidak pernah memuat seluruh dataset mentah ke memori Pandas atau `st.session_state`. File Parquet hasil olahan tanpa kolom `embedding` disimpan di HuggingFace Datasets, dan DuckDB hanya mengirimkan hasil agregasi ringkas (puluhan hingga ratusan baris) untuk dirender oleh Plotly.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik ringkasan: Total Artikel Teranalisis, Jumlah Portal Media (`source`), Rata-rata Panjang Kata per Artikel, serta Puncak Publikasi Harian Tertinggi beserta tren persentasenya.
2. **Filter Interaktif (Sidebar):**
   - Multiselect pemilihan portal media (`source`), slider rentang tanggal publikasi (`date`), filter kanal/rubrik hasil ekstraksi URL, dan kotak pencarian kata kunci judul.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** *Line chart* interaktif volume publikasi berita harian/bulanan dilengkapi *range slider* dan garis *moving average* 7-hari.
   - **Tab 2 — Analisis Distribusi & Anomali:** *Box plot* distribusi panjang artikel per portal media serta deteksi lonjakan volume berita harian (*outlier* peristiwa ekstrem).
   - **Tab 3 — Komparasi Portal & Kanal Berita:** *Bar chart* peringkat produktivitas portal media, proporsi kanal/rubrik berita, dan analisis jam publikasi tersibuk (*heatmap* hari vs jam).
   - **Tab 4 — Tabel Data Detail:** Cuplikan daftar judul, portal media, tanggal, dan ringkasan artikel terfilter (maksimal 100 baris pratinjau) dilengkapi tombol unduh ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Setiap anggota memegang satu peran, dan nilai perorangan dihitung dari rubrik peran tersebut (lihat bagian **Penilaian** di `README.md`).

| Anggota Tim | Peran | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------|-------------------------------------|
| Reva Trisdianto | Data Backend | Pengunduhan dan pembersihan data (`738 MB` CSV ke Parquet bersih), unggah Parquet ke HuggingFace Datasets, pengembangan `src/queries.py`, dan unit test di `tests/` |
| Nabila Aurellya Putri | Aplikasi Frontend | Pengembangan `app.py`: widget filter interaktif, visualisasi Plotly, implementasi caching (`@st.cache_data`), dan penyusunan narasi insight |
| Imam Prayuda | Repo & Deploy Maintainer | Pengaturan branch protection dan review PR, pemeliharaan GitHub Actions CI, konfigurasi `Dockerfile`, deployment ke Streamlit Community Cloud, serta pembaruan `README.md` |