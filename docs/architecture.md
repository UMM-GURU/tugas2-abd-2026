# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** TaxiPulse Analytics
**Topik / Judul Produk Data:** Dashboard Analitik Mobilitas, Prediksi Tarif & Deteksi Anomali NYC Yellow Taxi (Q1 2024)  

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah
Layanan transportasi taksi perkotaan di New York City (NYC) menghasilkan jutaan catatan perjalanan setiap bulan dengan variasi tarif, jarak, durasi, pola kemacetan per jam, serta metode pembayaran yang sangat dinamis antar wilayah (*borough* dan zona jemput/antar). Data mentah berukuran ratusan megabita (jutaan baris) sulit dieksplorasi secara langsung menggunakan spreadsheet konvensional maupun dimuat seluruhnya ke memori aplikasi web gratis. Oleh karena itu, diperlukan produk data analitik interaktif berbasis pemrosesan out-of-core yang mampu menyajikan tren mobilitas, estimasi tarif/durasi berbasis Machine Learning, serta deteksi perjalanan anomali secara cepat dan ringan.

### 1.2 Target Pengguna (Target Audience)
1. **Operator Armada & Pengelola Transportasi Kota:** Memantau distribusi permintaan perjalanan antar-*borough*, jam sibuk, dan rute terpadat untuk optimasi penempatan armada.
2. **Analis Harga & Auditor Operasional:** Mengidentifikasi perjalanan dengan tarif per mil atau kecepatan tidak wajar (anomali tarif, kesalahan argo, atau kemacetan ekstrem).
3. **Penumpang & Peneliti Mobilitas Perkotaan:** Memahami estimasi tarif dan durasi perjalanan berdasarkan jarak, waktu keberangkatan, serta rute (termasuk rute bandara JFK/LGA/EWR).

### 1.3 Nilai Tambah & Wawasan Utama
- Mengetahui pola permintaan harian dan per jam (hari kerja vs akhir pekan) di tiap *borough* NYC (Manhattan, Queens, Brooklyn, Bronx, Staten Island, EWR).
- Membandingkan perilaku pembayaran (Kartu Kredit vs Tunai) beserta rasio tip antar wilayah dan kategori jarak.
- Memperoleh prediksi tarif (USD) dan durasi perjalanan (menit) dari model *Gradient Boosting* yang dievaluasi pada data uji bulan berikutnya (*temporal split*), beserta fitur paling berpengaruh.
- Mendeteksi otomatis segmen waktu/wilayah dengan tingkat anomali tarif, kecepatan, maupun kemacetan tertinggi.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | NYC Taxi & Limousine Commission (TLC) Yellow Taxi Trip Records + Taxi Zone Lookup |
| **Sumber Resmi** | [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) (`https://d37ci6vzurychx.cloudfront.net/trip-data/`) |
| **Format Awal** | Apache Parquet (`yellow_tripdata_2024-01.parquet`, `2024-02`, `2024-03`) & CSV (`taxi_zone_lookup.csv`) |
| **Ukuran Data** | ~153 MB terkompresi Parquet (3 file bulanan, >9 juta baris mentah Q1 2024) |
| **Dimensi Waktu / Temporal** | 1 Januari 2024 – 31 Maret 2024 (Q1 2024), resolusi per detik/menit (`tpep_pickup_datetime`) |
| **Fitur / Kolom Kunci** | `tpep_pickup_datetime`, `tpep_dropoff_datetime`, `PULocationID`, `DOLocationID`, `trip_distance`, `passenger_count`, `payment_type`, `fare_amount`, `tip_amount`, `total_amount` |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

```mermaid
flowchart TD
    A["Dataset Mentah NYC TLC Q1 2024 (3 Parquet + Zone CSV)"] --> B["DuckDB Out-of-Core Engine (Cleaning, Deduplikasi, Join Zona)"]
    B -->|Tabel Bersih & Agregasi Ringan| C["Polars + Scikit-Learn (Deteksi Anomali & Model Regresi)"]
    C -->|Output Parquet Olahan| H["HuggingFace Datasets (Parquet Publik)"]
    H -->|read_parquet hf:// + Query Berparameter| D["DuckDB Query Engine (src/queries.py)"]
    D -->|Hasil Ringkas Terstruktur| E["Streamlit Caching (@st.cache_resource & @st.cache_data)"]
    E --> F["Interactive Sidebar Filters & KPI Cards"]
    F --> G["Plotly Interactive Charts & Narasi Insight (Streamlit Cloud)"]
```

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- Membaca beberapa file Parquet mentah secara langsung (`read_parquet(..., union_by_name=true)`) dan menggabungkannya dengan tabel referensi `taxi_zone_lookup.csv` secara out-of-core dengan batas memori dan *temp directory* terkonfigurasi.
- Melakukan validasi kualitas data, penghapusan duplikat, kalkulasi durasi/kecepatan/tip, agregasi harian & per jam, penentuan rute terpopuler, serta menjalankan kueri berparameter (`?`) dari dashboard terhadap dataset di HuggingFace Datasets (`hf://`).

### 4.2 Peran Polars & Analitik Lanjutan (Offline Pipeline)
- Mengelola tabel ringkasan kualitas data, transformasi fitur numerik berpresisi `Float32`, serta validasi hasil agregasi menggunakan Polars LazyFrame.
- **Deteksi Anomali:** Kombinasi batas IQR (tarif per mil & kecepatan) pada seluruh data bersih dan `IsolationForest` pada sampel berstrata.
- **Pemodelan Prediktif:** `HistGradientBoostingRegressor` (dibandingkan dengan baseline `Ridge`) menggunakan *temporal train/test split* (Januari–Februari 2024 untuk latih, Maret 2024 untuk uji) yang dievaluasi dengan metrik RMSE, MAE, R², dan MAPE.

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- Streamlit Community Cloud membatasi RAM sekitar **1 GB**. Pipeline offline memisahkan dataset penuh (`trips_cleaned.parquet`) dengan tabel agregasi ringan (`trips_daily_agg.parquet`, `trips_hourly_agg.parquet`, `trips_route_top.parquet`, `anomaly_summary.parquet`, `model_metrics.parquet`) yang diunggah ke HuggingFace Datasets.
- Aplikasi Streamlit menggunakan `@st.cache_resource` untuk koneksi DuckDB dan `@st.cache_data` untuk hasil kueri agregasi, sehingga data mentah jutaan baris tidak pernah dimuat langsung ke RAM aplikasi web.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik (`st.metric`): Total Perjalanan Terfilter, Rata-rata Tarif (USD), Rata-rata Jarak (mil), dan Tingkat Anomali / Rata-rata Tip (%).
2. **Filter Interaktif (Sidebar):**
   - Rentang tanggal / bulan (`st.date_input`), pemilihan *borough* (`st.multiselect`), metode pembayaran (`st.multiselect`), serta kategori jarak (`st.multiselect`).
3. **Panel Visualisasi Utama (Minimal 6 Grafik, >= 3 Jenis Plotly):**
   - **Tab 1 — Tren Temporal & Volume:** Line chart tren perjalanan & rata-rata tarif harian + moving average, serta Heatmap jam sibuk vs hari dalam minggu.
   - **Tab 2 — Analisis Wilayah & Rute:** Bar chart perbandingan antar-*borough*, Box plot distribusi tarif per kategori jarak/wilayah, serta tabel/bar Top Rute Zona.
   - **Tab 3 — Deteksi Anomali & Model ML:** Stacked/grouped bar tingkat anomali per wilayah, Scatter plot sebaran anomali (`IsolationForest`) & Actual vs Predicted tarif/durasi, serta Feature Importance & tabel metrik evaluasi model.
   - **Tab 4 — Kualitas Data & Cuplikan:** Funnel/bar audit pembersihan data dan tabel ringkasan terfilter yang aman terhadap hasil kosong.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Setiap anggota memegang satu peran, dan nilai perorangan dihitung dari rubrik peran tersebut (lihat bagian **Penilaian** di `README.md`).

| Anggota Tim | Peran | Tanggung Jawab Utama di Phase 1 – 4 |
|-------------|-------|-------------------------------------|
| Anggota 1 | Data Backend | `scripts/unduh_data.py`, `src/pipeline.py`, `src/queries.py`, `tests/`, `data/README.md`, unggah Parquet ke HuggingFace Datasets |
| Anggota 2 | Aplikasi Frontend | `app.py`, `.streamlit/config.toml`: filter interaktif, >= 6 visualisasi Plotly, `@st.cache_data`, kartu KPI, dan >= 5 narasi insight |
| Muhammad Nabil Farras Sulthan (`@mnabilfs`) | Repo & Deploy Maintainer | Inisiasi repo & branch protection, review PR, `.github/` CI & cron keep-alive, `Dockerfile`, `requirements.txt`, deploy Streamlit Cloud, `README.md`, rilis `v1.0` |
