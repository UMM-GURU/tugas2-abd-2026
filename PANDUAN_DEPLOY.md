# Panduan Deploy — Streamlit Community Cloud

Panduan ringkas memublikasikan dan menjaga dashboard tetap aktif di **Streamlit Community Cloud** (panduan resmi lengkap tersedia di [`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)).

---

## Mengapa Streamlit Community Cloud?

| Aspek | Penjelasan |
|-------|------------|
| **Platform resmi** | Dibangun oleh tim Streamlit; runtime identik dengan lokal (`streamlit run app.py`). |
| **Gratis & publik** | URL publik permanen (`*.streamlit.app`) untuk repositori GitHub publik, tanpa kartu kredit. |
| **Auto-deploy GitHub** | Setiap perubahan yang masuk ke branch `main` langsung dideploy ulang otomatis. |
| **Hemat RAM lewat `hf://`** | DuckDB membaca Parquet 542,4 MB langsung dari HuggingFace Datasets (`hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet`) dengan *Parquet column pruning* (hanya menarik 4 kolom ringan, bukan `news_text` 500 MB) sehingga pemakaian memori ~115 MB (aman di bawah batas 1 GB). |

---

## Langkah Deploy

1. Buka **https://share.streamlit.io/** lalu masuk dengan akun GitHub `@malthoft`.
2. Klik **Create app → Deploy a public app from GitHub** dan isi:
   - **Repository:** `malthoft/tugas2-abd-2026`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** `althof-tugas2-abd-2026`
3. Di **Advanced settings**, pilih **Python version: 3.12** (sama dengan CI & `Dockerfile`).
4. Klik **Deploy**.

### URL Dashboard Live

```text
https://althof-tugas2-abd-2026.streamlit.app/
```

---

## Verifikasi Setelah Live

Pastikan halaman live menampilkan:
- Judul **"Dashboard Analitik Isu Nasional Indonesia"**.
- 4 kartu KPI pada rentang default (`1 Jan 2025 – 31 Des 2026`, seluruh portal & wilayah):
  - **Total Artikel:** `622.3K` (`622.273` artikel)
  - **Rata-rata Panjang Judul:** `86,2 karakter`
  - **Portal Aktif:** `4.959`
  - **Wilayah Aktif:** `1.003`
- 5 tab lengkap beserta narasi insight: **Tren Temporal**, **Distribusi & Komposisi**, **Peta Wilayah**, **Analitik Lanjutan**, dan **Tabel Data**.
- Sidebar berisi 5 filter (`Wilayah Kab/Kota`, `Jenis Isu`, `Portal Berita`, `Rentang Tanggal`, `Granularitas Tren`) dengan tombol **Terapkan Filter**.

---

## Mengaktifkan Cron Keep-Alive (`jaga_app_aktif.yml`)

Streamlit Community Cloud menidurkan aplikasi setelah ±12 jam tanpa pengunjung. Repositori ini sudah menyertakan workflow `.github/workflows/jaga_app_aktif.yml` yang berjalan setiap 6 jam (`17 */6 * * *`) menggunakan Playwright headless.

Langkah aktivasi di GitHub (`malthoft/tugas2-abd-2026`):
1. Buka tab **Actions** → jika diminta, klik **I understand my workflows, go ahead and enable them**.
2. Buka **Settings → Secrets and variables → Actions → Variables → New repository variable**:
   - **Name:** `STREAMLIT_URL`
   - **Value:** `https://althof-tugas2-abd-2026.streamlit.app/`
3. Kembali ke tab **Actions → Jaga Dashboard Tetap Aktif**:
   - Klik **Enable workflow** jika tombol itu muncul (khusus repo fork).
   - Klik **Run workflow** untuk uji manual dan pastikan log menampilkan `Aplikasi tampil setelah ... detik.`

---

## Catatan Keamanan

- `.hf_token`, `.env`, dan `.streamlit/secrets.toml` masuk `.gitignore` dan `.dockerignore`, sehingga tidak pernah terunggah ke GitHub maupun masuk image Docker.
- Dataset `althof/tugas2-data` bersifat publik sehingga dashboard tidak memerlukan kredensial saat runtime.
