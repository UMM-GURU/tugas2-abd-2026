# Panduan Deploy — Streamlit Community Cloud

Panduan langkah demi langkah memublikasikan dashboard ke internet secara **gratis** melalui **Streamlit Community Cloud** (platform resmi dari pengembang Streamlit).

---

## Mengapa Streamlit Community Cloud (bukan Hugging Face Spaces)?

| Aspek | Penjelasan |
|-------|-----------|
| **Platform resmi** | Dibuat langsung oleh tim Streamlit; runtime identik dengan lokal (`streamlit run app.py`). |
| **Ketersediaan SDK** | Saat proyek dibuat, Hugging Face Space versi gratis tidak lagi menyediakan runtime Streamlit di hardware CPU gratis. Streamlit Cloud justru dirancang khusus untuk aplikasi Streamlit. |
| **Tanpa kuota harian** | HF free tier punya kuota `cpu-basic` yang dapat penuh dan menolak restart; Streamlit Cloud tidak memiliki kendala kuota harian untuk repo publik. |
| **Gratis & publik** | URL publik permanen (`*.streamlit.app`) untuk repo publik, tanpa syarat berbayar. |
| **Integrasi GitHub** | Setiap `git push` memicu redeploy otomatis. |
| **Praktik Big Data** | Data Parquet (542 MB) tidak disimpan di repo; diunduh otomatis saat runtime dari Hugging Face Datasets. |

---

## Langkah Deploy

### 1. Prasyarat
- Kode proyek sudah berada di repositori GitHub publik: `https://github.com/malthoft/tugas2-abd-2026`.
- Akun GitHub (`malthoft`) aktif.

### 2. Login
1. Buka **https://share.streamlit.io/**.
2. Klik **Continue with GitHub** dan masuk dengan akun `malthoft`.
3. Setujui permintaan akses repositori.

### 3. Buat aplikasi
1. Klik **New app** (pojok kanan atas).
2. Isi form:
   - **Repository:** `malthoft/tugas2-abd-2026`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. (Opsional) **Advanced settings** → ubah **App URL** menjadi `tugas2-dashboard` agar tautan lebih ringkas.
4. Klik **Deploy!**.

### 4. Proses build
- Streamlit Cloud otomatis menjalankan `pip install -r requirements.txt`.
- Aplikasi dijalankan dengan `streamlit run app.py`.
- Saat pertama berjalan, aplikasi **mengunduh Parquet bersih (542 MB)** dari Hugging Face Datasets (`pipeline.py::_pastikan_parquet`). Pemuatan pertama memakan waktu 1–3 menit — ini normal.

### 5. Buka dashboard
URL publik:
```
https://malthoft-tugas2-abd-2026.streamlit.app
```
(atau `...-tugas2-dashboard.streamlit.app` bila App URL diubah pada langkah 3).

### 6. Verifikasi
Pastikan dashboard menampilkan:
- Judul **"Dashboard Analitik Isu Nasional Indonesia"**.
- 4 kartu KPI berisi angka riil dari dataset (rentang default 1 Jan 2025 – 31 Des 2026: **622.273** artikel · rata-rata panjang **2.003** karakter · **4.959** portal · **1.003** wilayah).
- 5 tab: **Tren Temporal**, **Distribusi & Komposisi**, **Peta Wilayah**, **Analitik Lanjutan** (RMSE/MAE/sMAPE + Precision/Recall/F1), **Tabel Data**.
- Sidebar berisi form filter (Wilayah, Isu, Portal, Rentang Tanggal, Granularitas) dengan tombol **Terapkan Filter**.

---

## Pembaruan Aplikasi
Setiap `git push` ke branch `main` akan memicu redeploy otomatis di Streamlit Cloud — tidak perlu konfigurasi ulang.

## Catatan Keamanan
- Berkas `.hf_token` dan berkas `.env` bersifat rahasia, di-gitignore, dan **tidak pernah** diunggah ke repositori.
- Data Parquet bersifat publik (diunduh dari Hugging Face Datasets publik), sehingga tidak memerlukan kredensial saat runtime.
