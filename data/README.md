# Dataset Documentation — NUSA DATA

## 1. Informasi Dataset

- **Nama Dataset:** Indonesia 100m Population (WorldPop)
- **Produk:** NUSA DATA — Indonesia Population Analytics Dashboard
- **Sumber:** WorldPop, University of Southampton
- **URL Sumber:** https://hub.worldpop.org/doi/10.5258/SOTON/WP00114
- **Periode:** 2010, 2015, dan 2020
- **Format Data Mentah:** GeoTIFF (.tif)
- **Ukuran Data Mentah:** Sekitar 881 MB per file atau 2,64 GB total.
- **Dimensi Raster:** 55.234 kolom × 20.287 baris.
- **Jumlah Sel:** 1.120.532.158 sel per raster.
- **Resolusi Spasial:** Sekitar 100 meter.
- **Tipe Data:** Float32.
- **Metrik:** Estimasi jumlah penduduk per sel raster.

## 2. Lokasi Penyimpanan Dataset

Dataset mentah disimpan di Hugging Face Datasets agar dapat diakses tanpa memasukkan file GeoTIFF berukuran besar ke dalam repositori GitHub.

**Repositori Dataset:**

https://huggingface.co/datasets/SYIFASATRIO/nusa-data-population-indonesia

### Daftar File Data Mentah

| Tahun | Nama File | Format |
|---|---|---|
| 2010 | IDN_ppp_v2b_2010_UNadj.tif | GeoTIFF |
| 2015 | IDN_ppp_v2b_2015_UNadj.tif | GeoTIFF |
| 2020 | IDN_ppp_v2b_2020_UNadj.tif | GeoTIFF |

Semua file mentah tersedia pada direktori `raw/` di repositori Hugging Face.

## 3. Struktur Penyimpanan

Struktur penyimpanan data dalam proyek:

```text
NUSA-DATA/
├── data/
│   ├── processed/
│   │   └── population_grid.parquet
│   └── README.md
│
└── src/
    ├── pipeline.py
    ├── queries.py
    └── utils.py

Hugging Face Dataset/
└── raw/
    ├── IDN_ppp_v2b_2010_UNadj.tif
    ├── IDN_ppp_v2b_2015_UNadj.tif
    └── IDN_ppp_v2b_2020_UNadj.tif
```

## 4. Skema Data Hasil Pengolahan

Data mentah berupa raster GeoTIFF diproses menjadi data tabular berformat Parquet.

**File hasil pengolahan:** `data/processed/population_grid.parquet`

| Kolom | Tipe Data | Deskripsi |
|---|---|---|
| year | Int16 | Tahun pengamatan |
| grid_row | Int32 | Indeks baris grid |
| grid_col | Int32 | Indeks kolom grid |
| longitude | Float64 | Koordinat bujur grid |
| latitude | Float64 | Koordinat lintang grid |
| population_sum | Float64 | Total estimasi populasi pada grid |
| pixel_count | Int64 | Jumlah piksel valid dalam grid |
| population_mean | Float64 | Rata-rata estimasi populasi per piksel dalam grid |

Data hasil pengolahan berisi agregasi grid spasial untuk tahun 2010, 2015, dan 2020.

## 5. Proses Pengolahan Data

1. Membaca metadata dan raster GeoTIFF menggunakan Rasterio.
2. Memeriksa dimensi, resolusi, koordinat, tipe data, dan nilai NoData.
3. Membersihkan nilai NoData dan nilai yang tidak valid.
4. Membaca raster secara bertahap menggunakan windowed processing agar penggunaan memori lebih efisien.
5. Melakukan agregasi estimasi populasi berdasarkan grid spasial.
6. Menghitung jumlah populasi, jumlah piksel valid, dan rata-rata populasi setiap grid.
7. Menyimpan hasil pengolahan ke format Parquet.
8. Menggunakan Polars untuk transformasi dan pengolahan data tabular.
9. Menggunakan DuckDB untuk kueri dan analisis data.
10. Menyajikan hasil analisis melalui dashboard interaktif Streamlit.

## 6. Penyimpanan dan Pengelolaan Data

- Dataset mentah GeoTIFF disimpan di Hugging Face Datasets.
- Data hasil pengolahan disimpan di `data/processed/`.
- File data berukuran besar tidak dimasukkan ke dalam repositori GitHub.
- Direktori data mentah dan hasil pengolahan yang tidak perlu dilacak Git dilindungi melalui `.gitignore`.
- Dashboard menggunakan data Parquet hasil pengolahan untuk menjalankan analisis.

## 7. Atribusi dan Referensi

Dataset bersumber dari WorldPop, University of Southampton.

Referensi resmi:

https://hub.worldpop.org/doi/10.5258/SOTON/WP00114

Repositori dataset:

https://huggingface.co/datasets/SYIFASATRIO/nusa-data-population-indonesia

Penggunaan dataset mengikuti ketentuan lisensi dan atribusi yang ditetapkan oleh penyedia data.


## 8. Analitik Lanjutan: Deteksi Anomali

Proyek ini menyediakan analisis deteksi anomali menggunakan algoritma
Isolation Forest melalui modul `src/anomaly_model.py`.

### Metode

1. Membaca hanya kolom `population_sum`, `population_mean`, dan
   `pixel_count` dari file Parquet.
2. Melakukan transformasi `log1p` untuk mengurangi kemencengan distribusi
   nilai populasi.
3. Membagi data menjadi 80% data latih dan 20% data uji menggunakan
   `random_state=42`.
4. Melatih Isolation Forest hanya menggunakan data latih.
5. Membuat anomali simulasi pada sebagian data uji dengan menaikkan
   `population_sum` dan `population_mean` sebesar 20 kali.
6. Mengevaluasi prediksi menggunakan precision, recall, F1-score,
   ROC-AUC, dan confusion matrix.

Anomali simulasi digunakan karena dataset tidak menyediakan label
ground-truth untuk anomali. Oleh sebab itu, hasil evaluasi mengukur
kemampuan model mengenali anomali buatan dalam skenario eksperimen,
bukan akurasi identifikasi anomali populasi yang telah diverifikasi.

### Hasil Evaluasi

Dengan parameter awal `contamination=0.05`, `anomaly_multiplier=20`,
dan `random_state=42`, diperoleh hasil:

| Metrik | Hasil |
|---|---:|
| Data latih | 8.793 |
| Data uji normal | 2.199 |
| Anomali simulasi | 220 |
| Precision | 0,379 |
| Recall | 0,377 |
| F1-score | 0,378 |
| ROC-AUC | 0,797 |

Confusion matrix dengan urutan kelas normal (0) dan anomali (1):

| | Prediksi normal | Prediksi anomali |
|---|---:|---:|
| Aktual normal | 2.063 | 136 |
| Aktual anomali | 137 | 83 |

### Strategi Penggunaan Memori

Model tidak membaca raster GeoTIFF mentah berukuran gigabyte.
Model hanya membaca tiga kolom fitur dari Parquet hasil agregasi.
Transformasi dilakukan pada data tabular terpilih dan model menerima
matriks fitur NumPy berukuran terbatas. Strategi ini menghindari
pemrosesan ulang seluruh raster untuk analisis anomali.

### Keterbatasan

- Anomali pada evaluasi merupakan data simulasi, bukan label kejadian nyata.
- Hasil metrik bergantung pada skenario dan faktor pengali anomali.
- Nilai `contamination` memengaruhi ambang klasifikasi Isolation Forest.
- Hasil model perlu divalidasi lebih lanjut menggunakan data anomali
  berlabel apabila tersedia.
