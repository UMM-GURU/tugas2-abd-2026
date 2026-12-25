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
    C -->|Output Parquet Olahan| H["HuggingFace Datasets (IniGipp/tugas2bigdata)"]
    H -->|read_parquet hf:// + Query Berparameter| D["DuckDB Query Engine (src/queries.py)"]
    D -->|Hasil Ringkas Terstruktur| E["Streamlit Caching (@st.cache_resource & @st.cache_data)"]
    E --> F["Sidebar Global Filters & KPI Strip"]
    F --> G["Multi-Page Plotly Dashboard (app.py + pages/ di Streamlit Cloud)"]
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

## 5. Rencana & Struktur Tampilan Dashboard (Multi-Page UI)

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik (`st.metric`): Total Perjalanan, Rata-rata Tarif (USD), Rata-rata Jarak (mil), dan Rata-rata Tip (%).
2. **Filter Global Interaktif (Sidebar):**
   - Rentang tanggal (`st.date_input`), pemilihan *borough* (`st.multiselect`), metode pembayaran (`st.multiselect`), serta kategori jarak (`st.multiselect`).
3. **Navigasi Multi-Halaman (`app.py` + `pages/`):**
   - **Halaman 1 — Ringkasan & Tren (`pages/1_Ringkasan_Tren.py`):** Line chart tren volume & tarif harian dengan *moving average* 7 hari, serta Heatmap kepadatan dan kecepatan rata-rata per hari × jam.
   - **Halaman 2 — Wilayah & Rute (`pages/2_Wilayah_Rute.py`):** Bar chart Top-N rute terpadat, perbandingan antar-*borough* & metode bayar, serta grafik kuantil distribusi tarif (min, median, P95, max).
   - **Halaman 3 — Anomali & Model ML (`pages/3_Anomali_ML.py`):** Bar chart tingkat & komposisi anomali per *borough*, scatter plot `IsolationForest`, perbandingan metrik model regresi (`Ridge` vs `HistGradientBoostingRegressor`), *feature importance*, dan scatter *actual vs predicted* data uji Maret 2024.
   - **Halaman 4 — Simulasi (`pages/4_Simulasi.py`):** Estimator interaktif tarif, durasi, tip, dan risiko kemacetan/anomali berdasarkan skenario jarak, jam, hari, *borough*, dan metode pembayaran.
   - **Halaman 5 — Kualitas & Insight (`pages/5_Kualitas_Insight.py`):** 6 narasi insight dinamis bernomor, funnel audit penyaringan data pipeline, serta cuplikan tabel terfilter yang aman terhadap hasil kosong.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Setiap anggota memegang satu peran, dan nilai perorangan dihitung dari rubrik peran tersebut (lihat bagian **Penilaian** di `README.md`).

| Anggota Tim | Peran | Tanggung Jawab Utama di Phase 1 – 4 |
|-------------|-------|-------------------------------------|
| Aglifah Alfarabi Basri (`@aglifahalfb`) | Data Backend | `scripts/unduh_data.py`, `src/pipeline.py`, `src/queries.py`, `tests/test_queries.py`, `data/README.md`, unggah Parquet olahan ke HuggingFace Datasets (`IniGipp/tugas2bigdata`) |
| Rikza Ahmad Nur Muhammad (`@SaKaSe2`) | Aplikasi Frontend | `.streamlit/config.toml`, `app.py`, `pages/ui_core.py`, `pages/1_Ringkasan_Tren.py` s.d. `pages/5_Kualitas_Insight.py`: filter sidebar, KPI, >= 6 grafik Plotly, `@st.cache_data`, simulasi, dan narasi insight |
| Muhammad Nabil Farras Sulthan (`@mnabilfs`) | Repo & Deploy Maintainer | Inisiasi repo & branch protection, review & merge PR, `.github/` CI & cron keep-alive, `Dockerfile`, `.dockerignore`, `requirements.txt`, `docs/architecture.md`, deploy Streamlit Community Cloud, `README.md`, rilis `v1.0` |
