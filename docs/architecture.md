# Architecture Document — NUSA DATA

## 1. Identitas Produk Data

- **Nama Produk:** NUSA DATA — Indonesia Population Analytics Dashboard
- **Nama Kelompok:** NUSA DATA Team
- **Topik:** Analisis Distribusi dan Perubahan Populasi Indonesia Berbasis Data Spasial WorldPop
- **Sumber Dataset:** WorldPop, University of Southampton
- **Periode Data:** 2010, 2015, dan 2020

## 2. Deskripsi Arsitektur

NUSA DATA merupakan produk analitik Big Data yang mengolah data populasi Indonesia dari raster WorldPop beresolusi sekitar 100 meter.

Setiap raster memiliki lebih dari satu miliar sel. Oleh karena itu, pemrosesan dilakukan secara bertahap menggunakan Rasterio windowed processing agar tidak membutuhkan seluruh data dalam memori.

Hasil pengolahan diagregasi berdasarkan grid spasial 0,25 derajat dan disimpan dalam format Parquet untuk analisis lebih lanjut.

## 3. Diagram Arsitektur Data dan Aliran Informasi

```mermaid
flowchart TD
    A["WorldPop GeoTIFF<br/>2010, 2015, 2020"]
    B["Rasterio<br/>Windowed Processing"]
    C["Data Cleaning<br/>NoData Validation"]
    D["Spatial Aggregation<br/>Grid 0.25 Degree"]
    E["Parquet Dataset"]
    F["Hugging Face Datasets<br/>Parquet Storage"]
    G["DuckDB<br/>SQL Analytics"]
    H["Polars<br/>Data Transformation"]
    I["Streamlit Cache<br/>st.cache_data"]
    J["Streamlit Dashboard"]
    K["Plotly<br/>Charts and Maps"]
    L["Streamlit Community Cloud<br/>Deployment"]

    A --> B --> C --> D --> E
    E --> F --> G --> H --> I --> J --> K --> L
```

### Penjelasan Alur

1. WorldPop GeoTIFF menjadi sumber data populasi.
2. Rasterio membaca metadata dan nilai raster menggunakan windowed processing.
3. Data dibersihkan dari nilai NoData dan nilai tidak valid.
4. Data diagregasi berdasarkan grid spasial 0,25 derajat.
5. Hasil preprocessing disimpan dalam format Parquet.
6. Dataset Parquet disimpan di Hugging Face Datasets.
7. DuckDB menjalankan kueri SQL untuk analisis data.
8. Polars melakukan transformasi dan perhitungan metrik.
9. Streamlit caching mengurangi pengulangan proses kueri.
10. Streamlit menampilkan dashboard interaktif.
11. Plotly menyajikan grafik dan visualisasi peta.
12. Aplikasi di-deploy melalui Streamlit Community Cloud.

## 4. Rencana Pemrosesan Data dan Strategi Caching

### 4.1 Peran DuckDB

DuckDB digunakan sebagai mesin analitik SQL untuk membaca dan mengolah dataset Parquet.

Operasi analitik meliputi:
- Menghitung total estimasi populasi.
- Membandingkan populasi berdasarkan tahun.
- Mengurutkan grid berdasarkan jumlah populasi.
- Menghitung ringkasan statistik.
- Mengidentifikasi grid dengan nilai populasi yang tidak biasa.

### 4.2 Peran Polars

Polars digunakan untuk transformasi data dan perhitungan statistik.

Operasi yang dilakukan meliputi:
- Transformasi hasil kueri.
- Perhitungan moving average.
- Pengolahan ringkasan statistik.
- Deteksi anomali menggunakan metode IQR.

### 4.3 Strategi Optimasi Memori dan Caching

Strategi yang digunakan:

1. Menggunakan Rasterio windowed processing untuk membaca raster per bagian.
2. Menghindari pemuatan seluruh raster ke RAM.
3. Menyimpan hasil preprocessing dalam Parquet.
4. Menggunakan DuckDB untuk analisis data.
5. Menggunakan Polars untuk transformasi data.
6. Menggunakan `@st.cache_data` untuk menyimpan hasil kueri.
7. Membatasi jumlah data yang dikirim ke komponen visualisasi.
8. Menghindari penyimpanan dataset mentah dalam Streamlit session state.

## 5. Rencana Tampilan Dashboard

Dashboard NUSA DATA dirancang dengan tampilan modern, informatif, dan mudah digunakan.

### 5.1 Header dan KPI Metrics

Empat indikator utama:
1. Total Estimasi Populasi.
2. Jumlah Grid yang Dianalisis.
3. Grid dengan Populasi Tertinggi.
4. Perubahan Estimasi Populasi.

### 5.2 Sidebar Filter

Fitur filter meliputi:
- Pemilihan tahun pengamatan.
- Pemilihan grid spasial.
- Pemilihan rentang populasi.
- Pemilihan jenis analisis.

### 5.3 Tab 1 — Population Overview

Menampilkan:
- Ringkasan estimasi populasi.
- Perbandingan populasi antarperiode.
- Ranking grid.
- Grafik distribusi populasi.

### 5.4 Tab 2 — Temporal Analysis

Menampilkan:
- Perbandingan estimasi populasi 2010, 2015, dan 2020.
- Grafik perubahan populasi.
- Persentase pertumbuhan.
- Analisis tren antarperiode.

### 5.5 Tab 3 — Spatial Analysis

Menampilkan:
- Peta distribusi populasi.
- Peta kepadatan populasi berdasarkan grid.
- Perbandingan distribusi antarperiode.
- Informasi grid berdasarkan hasil agregasi spasial.

### 5.6 Tab 4 — Data Explorer

Menampilkan:
- Tabel hasil pengolahan.
- Filter data.
- Eksplorasi data.
- Download hasil analisis dalam format CSV.

## 6. Pembagian Tugas dan Tanggung Jawab

| Anggota | Peran | Tanggung Jawab |
|---|---|---|
| Syifa Satrio Adji | Data Backend + Repo & Deploy Maintainer | Pipeline data, pengolahan Parquet, DuckDB, Polars, pengujian, integrasi repository, GitHub Actions, dan deployment |
| Viko Novandini | Aplikasi Frontend | Pengujian tampilan dashboard, pemeriksaan UI, dan dokumentasi demo |

## 7. Teknologi yang Digunakan

| Teknologi | Fungsi |
|---|---|
| Python | Bahasa pemrograman utama |
| Rasterio | Pembacaan dan pengolahan raster |
| NumPy | Operasi numerik raster |
| DuckDB | Analisis data menggunakan SQL |
| Polars | Transformasi data |
| PyArrow | Penyimpanan dan pembacaan Parquet |
| Hugging Face Datasets | Penyimpanan dataset Parquet |
| Streamlit | Dashboard interaktif |
| Plotly | Visualisasi grafik dan peta |
| Docker | Containerization dan pengujian lokal |
| GitHub Actions | Otomatisasi CI/CD |
| Streamlit Community Cloud | Hosting dashboard |

## 8. Target Pengembangan

| Fase | Target |
|---|---|
| Phase 1 | Proposal, identitas, dan arsitektur |
| Phase 2 | Pipeline data, DuckDB, Polars, dan Parquet |
| Phase 3 | Dashboard Streamlit dan visualisasi |
| Final Release | Pengujian, deployment, dokumentasi, dan video demo |

## 9. Kesimpulan

NUSA DATA merupakan produk analitik Big Data yang dikembangkan untuk membantu eksplorasi distribusi dan perubahan populasi Indonesia menggunakan dataset WorldPop.

Dengan memanfaatkan Rasterio, DuckDB, Polars, Streamlit, dan Plotly, proyek ini mengintegrasikan pengolahan data berskala besar dengan visualisasi interaktif.

Produk ini diharapkan mampu memberikan informasi estimasi populasi yang lebih mudah dipahami serta menjadi contoh penerapan teknologi Big Data dalam analisis kependudukan.
