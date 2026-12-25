# Panduan Dataset — TaxiPulse Analytics (NYC Yellow Taxi Q1 2024)

Folder ini digunakan untuk menyimpan dataset mentah (`data/raw/`) dan hasil pemrosesan (`data/processed/`) secara lokal.

> **PENTING:** File `.parquet` dan `.csv` berukuran besar di `data/raw/` dan `data/processed/` diabaikan oleh `.gitignore` agar tidak masuk ke repository GitHub. Dataset olahan diunggah ke **HuggingFace Datasets** dan dibaca langsung oleh dashboard melalui protokol `hf://`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** NYC Taxi & Limousine Commission (TLC) Yellow Taxi Trip Records + Taxi Zone Lookup (Q1 2024)
- **Sumber Data:** [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) (`https://d37ci6vzurychx.cloudfront.net/trip-data/`)
- **Ukuran File Mentah:** ~153 MB terkompresi Parquet (3 file bulanan: `2024-01`, `2024-02`, `2024-03` + `taxi_zone_lookup.csv`)
- **Jumlah Baris:** >9 juta baris mentah Q1 2024
- **Format File:** Apache Parquet (`yellow_tripdata_YYYY-MM.parquet`) & CSV (`taxi_zone_lookup.csv`)
- **Dataset Olahan (HuggingFace Datasets):** `https://huggingface.co/datasets/IniGipp/tugas2bigdata`

---

## Instruksi Pengunduhan & Penyiapan Data

### 1. Unduh Dataset Mentah
```bash
python scripts/unduh_data.py
```
Opsi tambahan:
```bash
python scripts/unduh_data.py --months 2024-01 2024-02 2024-03 --force
```

### 2. Jalankan Pipeline Pemrosesan & ML (Offline)
```bash
python -m src.pipeline
```
Pipeline ini menggunakan **DuckDB** (out-of-core), **Polars**, dan **Scikit-Learn** untuk membersihkan data, membuat agregasi ringan, mendeteksi anomali, serta melatih model regresi ke folder `data/processed/`.

### 3. Unggah Hasil Olahan ke HuggingFace Datasets
```bash
hf auth login
hf upload IniGipp/tugas2bigdata data/processed . --repo-type dataset
```

---

## Skema Output Olahan (`data/processed/`)

| Nama File | Deskripsi | Kolom Kunci |
|-----------|-----------|-------------|
| `trips_cleaned.parquet` | Data perjalanan bersih hasil filter & deduplikasi | `pickup_dt`, `tanggal`, `bulan`, `jam`, `pu_borough`, `pu_zone`, `do_borough`, `do_zone`, `trip_distance`, `duration_min`, `speed_mph`, `fare_amount`, `tip_amount`, `total_amount`, `tip_pct`, `payment_label`, `kategori_jarak` |
| `data_quality_stats.parquet` | Ringkasan audit penyaringan data per tahap | `urutan`, `tahap`, `jumlah_baris`, `persentase_tersisa` |
| `trips_daily_agg.parquet` | Agregasi harian per *borough*, metode bayar, dan kategori jarak | `tanggal`, `bulan`, `wilayah`, `payment_label`, `kategori_jarak`, `trip_count`, `sum_fare`, `sum_tip`, `sum_total`, `sum_distance`, `sum_duration`, `sum_speed`, `min_fare`, `max_fare`, `p50_fare`, `p95_fare` |
| `trips_hourly_agg.parquet` | Agregasi pola per jam, hari, *borough*, dan metode bayar | `bulan`, `wilayah`, `hari_idx`, `hari_nama`, `is_weekend`, `jam`, `payment_label`, `trip_count`, `sum_fare`, `sum_tip`, `sum_total`, `sum_distance`, `sum_duration`, `sum_speed` |
| `trips_route_top.parquet` | Top 500 rute zona jemput $\rightarrow$ antar | `pu_borough`, `pu_zone`, `do_borough`, `do_zone`, `trip_count`, `avg_fare`, `avg_distance`, `avg_duration`, `total_revenue` |
| `anomaly_summary.parquet` | Ringkasan jumlah anomali IQR per bulan, wilayah, dan jam | `bulan`, `wilayah`, `jam`, `total_trips`, `anom_tarif_tinggi`, `anom_kecepatan_tinggi`, `anom_macet_ekstrem`, `total_anomali` |
| `anomaly_samples.parquet` | 5.000 sampel berstrata hasil skor `IsolationForest` | `bulan`, `wilayah`, `pu_zone`, `do_zone`, `jam`, `trip_distance`, `duration_min`, `fare_amount`, `speed_mph`, `fare_per_mile`, `anomaly_score`, `is_iforest_anomaly`, `kategori_anomali` |
| `model_metrics.parquet` | Evaluasi model *Temporal Split* (`Ridge` & `HistGradientBoostingRegressor`) | `target`, `model`, `rmse`, `mae`, `r2`, `mape_pct`, `train_rows`, `test_rows`, `train_seconds` |
| `model_feature_importance.parquet` | *Permutation feature importance* model prediksi tarif & durasi | `target`, `fitur_kode`, `fitur`, `importance_mean`, `importance_std` |
| `model_predictions.parquet` | 5.000 sampel hasil prediksi vs aktual pada data uji Maret 2024 | `wilayah`, `kategori_jarak`, `jam`, `trip_distance`, `actual_fare`, `predicted_fare`, `residual_fare`, `actual_duration`, `predicted_duration`, `residual_duration` |
