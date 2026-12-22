# Tugas 2: Data Product — Dashboard Analitik Interaktif

Data product individu untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika).
Dashboard interaktif berbasis Streamlit untuk menjelajahi **640 ribu artikel berita nasional Indonesia (2024–2026)** secara cepat menggunakan DuckDB (`hf://`) dan Polars.

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Tipe Tugas** | Individu (fork dari [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026)) |
| **Diumumkan** | Pertemuan 8 (Phase 1); repositori dibagikan Pertemuan 9 |
| **Platform Pengumpulan** | GitHub (fork [`malthoft/tugas2-abd-2026`](https://github.com/malthoft/tugas2-abd-2026)) & Streamlit Community Cloud |
| **Bobot Penilaian** | 30% dari Nilai Akhir Mata Kuliah (Sub-CPMK 3 dan 4) |
| **Deadline Final** | Minggu 14 |

---

## Jenis Data

- Data **tabular** (CSV/Parquet), minimal >1 juta baris atau >500 MB, dengan kolom waktu dan kategori/wilayah.
- Data **teks** (ulasan, tweet, berita) boleh, asalkan tiap baris punya metadata (waktu, kategori/wilayah) dan dihitung per dokumen.
- Pemrosesan NLP (sentimen, topik, kata kunci) dilakukan **offline**; dashboard hanya membaca hasilnya dalam Parquet.
- Korpus teks murni tanpa metadata **tidak diterima**.

---

## Tahapan Milestone Pengerjaan (Incremental Milestones)

| Fase | Diberikan | Target Check-in | Deliverable Utama |
|------|:---------:|:---------------:|-------------------|
| **Phase 1: Pitch dan Architecture** | Pertemuan 8 | Pertemuan 10 | Fork repositori dan pengisian `identitas.md`, pengajuan proposal topik dan skema arsitektur data di `docs/architecture.md`. |
| **Phase 2: Data Pipeline dan Query Engine** | Pertemuan 10 | Pertemuan 11 | Integrasi DuckDB/Polars backend, skrip ekstraksi data dan caching efisien siap dihubungkan ke Streamlit. |
| **Phase 3: Streamlit UI dan Deploy** | Pertemuan 11 | Pertemuan 12 | Prototype dashboard live di Streamlit Community Cloud, CI hijau di GitHub Actions, pengujian interaktivitas widget dan chart Plotly. |
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video presentasi 3–4 menit, penyelesaian laporan `README.md`. Tautan video dan dashboard di README paling lambat Minggu 14 (lihat **Video Presentasi**). Tidak ada presentasi di kelas. |

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Dikerjakan **individu**, sehingga ketiga peran dipegang satu mahasiswa.

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | Muhammad Althof Taqiyyuddin (202310370311023) | **Data Backend + Aplikasi Frontend + Repo & Deploy Maintainer** | `src/`, `tests/`, `data/README.md`, `app.py`, `.streamlit/config.toml`, `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, dataset di HuggingFace Datasets |

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** https://althof-tugas2-abd-2026.streamlit.app/
- **Dataset Olahan (HuggingFace Datasets):** https://huggingface.co/datasets/althof/tugas2-data
- **Video Presentasi (3–4 Menit):** _[tambahkan tautan YouTube Unlisted / Google Drive setelah direkam]_

---

## Pitch & Ringkasan Produk

> Setiap hari ribuan artikel berita Indonesia terbit di ribuan portal dengan topik beragam. Tanpa alat bantu, sulit melacak **isu apa yang paling dominan**, **portal mana yang paling aktif**, **wilayah mana yang paling sering diberitakan**, serta **kapan terjadi lonjakan anomali**. Dashboard ini merangkum **640.000 artikel berita nasional (542,4 MB)** ke dalam 5 tab interaktif: **Tren Temporal** (volume + MA-7), **Distribusi & Komposisi** (komposisi isu + Pareto 20 portal), **Peta Wilayah** (20 kab/kota teratas), **Analitik Lanjutan** (peramalan volume harian + deteksi anomali Isolation Forest lengkap dengan RMSE/MAE/sMAPE dan Precision/Recall/F1), serta **Tabel Data** (sampel 1.000 artikel + unduh CSV).

Detail arsitektur lengkap tersedia di [`docs/architecture.md`](docs/architecture.md).

---

## Dataset

| Parameter | Nilai |
|-----------|-------|
| **Sumber Asli** | [ardimardiana/indonesian-political-news-clean](https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean) |
| **Dataset Olahan (HF Datasets)** | [althof/tugas2-data](https://huggingface.co/datasets/althof/tugas2-data) (`hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet`) |
| **Ukuran & Skala** | **542,4 MB** · **640.000 baris** (**622.433** valid 2024–2026; **622.273** pada rentang default 2025–2026) |
| **Format** | Parquet (kompresi ZSTD), 10 kolom |
| **Cakupan** | 4.959 portal berita · 1.003 kabupaten/kota |

> **Catatan kualitas data:** Kolom `news_intent` dari sumber asli rusak berformat JSON bertingkat (638.656 nilai unik) dan **tidak dipakai**. Kategori isu dibangun ulang melalui pencocokan kata kunci pada `news_title` (`Bencana`, `Politik`, `Kriminal`, `Ekonomi/APBD`, `Olahraga`, `Sosial/Budaya`, `Lainnya`). Kolom `news_text` (±500 MB) sengaja tidak ditarik saat runtime dashboard berkat *Parquet column pruning* DuckDB lewat `hf://`.

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Akses dashboard di browser melalui: `http://localhost:8501`.
Jika berkas lokal `data/processed/berita_politik_640rb.parquet` belum ada, DuckDB otomatis membaca langsung dari HuggingFace Datasets (`hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet`). Untuk menyusun ulang berkas lokal dari sumber mentah, jalankan `python src/download_dataset.py`.

### 2. Menjalankan Unit Test & Lint

```bash
python -m pytest -q
ruff check src app.py --select=E9,F63,F7,F82
```

### 3. Menjalankan di Lingkungan Docker (Bukti Reprodusibilitas)

```bash
docker build -t bigdata-dashboard .
docker run --rm -p 8501:8501 bigdata-dashboard
```

---

## Deploy dan CI/CD

Langkah lengkap ada di **[`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)** dan **[`PANDUAN_DEPLOY.md`](PANDUAN_DEPLOY.md)**. Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                  │
                                         dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

- **Streamlit Community Cloud** tidak memakai Docker: environment dibangun dari `requirements.txt` (Python 3.12). `Dockerfile` tetap dipertahankan sebagai bukti reprodusibilitas lokal (dilengkapi `.dockerignore` agar file lokal dan rahasia tidak masuk image).
- **CI (`.github/workflows/lint_check.yml`)** menjalankan `compileall` → `ruff` (`E9,F63,F7,F82`) → `pytest` → cek `docs/architecture.md`.
- **Cron Keep-Alive (`.github/workflows/jaga_app_aktif.yml`)** menjalankan Playwright headless setiap 6 jam (`17 */6 * * *`) untuk membuka `https://althof-tugas2-abd-2026.streamlit.app/` agar aplikasi tidak tidur saat masa penilaian.

---

## Struktur Folder Repositori

```text
.
├── .devcontainer/
│   └── devcontainer.json        # Konfigurasi devcontainer / Codespaces
├── .github/
│   ├── scripts/
│   │   └── bangunkan_app.py     # Membuka dashboard agar tidak tidur (dipakai jaga_app_aktif.yml)
│   └── workflows/
│       ├── lint_check.yml       # CI GitHub Actions: compile, lint, pytest
│       └── jaga_app_aktif.yml   # Cron setiap 6 jam: jaga dashboard Streamlit tetap aktif
├── .streamlit/
│   └── config.toml              # Konfigurasi tema Streamlit
├── data/
│   └── README.md                # Dokumentasi skema & akses dataset (HF Datasets + lokal)
├── docs/
│   ├── architecture.md          # Dokumen Arsitektur & Overview Produk Data
│   └── tutorial_deploy.md       # Tutorial deploy, CI/CD, & cron keep-alive
├── src/
│   ├── analitik.py              # Peramalan volume (regresi lag) + deteksi anomali (Isolation Forest)
│   ├── download_dataset.py      # Skrip unduh & susun ulang Parquet bersih dari sumber asli
│   ├── pipeline.py              # Modul kompatibilitas / pembungkus ke src/queries.py
│   ├── queries.py               # Query engine DuckDB berparameter (?) + baca langsung hf://
│   └── utils.py                 # Utilitas format angka ringkas
├── tests/
│   └── test_queries.py          # Unit test otomatis (pytest) untuk queries, isu, & analitik
├── app.py                       # Aplikasi utama Streamlit (4 KPI, 5 tab, narasi insight, Plotly)
├── .dockerignore                # Mengecualikan file rahasia, .venv, & data besar dari image Docker
├── Dockerfile                   # Container untuk menjalankan lokal (bukti reprodusibilitas)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran
├── PANDUAN_DEPLOY.md            # Ringkasan deploy Streamlit Community Cloud
├── PRESENTASI.md                # Skrip video presentasi & demo (3–4 menit)
├── requirements.txt             # Daftar pustaka Python dengan versi minimum
└── README.md                    # Laporan utama proyek
```

---

## Insight Utama

Berdasarkan rentang default dashboard (`1 Jan 2025 – 31 Des 2026`, seluruh portal & wilayah):

1. **Skala & Cakupan Nasional:** Terdapat **622.273 artikel valid** (dari 640.000 baris mentah) yang diterbitkan oleh **4.959 portal berita** dan mencakup **1.003 kabupaten/kota**, dengan rata-rata panjang judul **86,2 karakter** (dan rata-rata panjang isi teks 2.003 karakter).
2. **Dominasi Isu Politik, Ekonomi, dan Bencana:** Pada grafik komposisi isu (Tab *Distribusi & Komposisi*), kategori umum **Lainnya** menempati **328.482 artikel (52,8%)**, sedangkan di antara isu terklasifikasi, **Politik** tertinggi (**77.483** artikel / 12,5%), diikuti **Ekonomi/APBD** (**66.124** / 10,6%), **Bencana** (**56.318** / 9,1%), **Kriminal** (**42.965** / 6,9%), **Sosial/Budaya** (**41.000** / 6,6%), dan **Olahraga** (**9.901** / 1,6%).
3. **Konsentrasi Tinggi pada Kurva Pareto Portal:** Di dalam **20 portal teratas** (159.713 artikel), dua portal saja — `rri.co.id` (**47.934** artikel / **30,0%**) dan `tribunnews.com` (**27.210** / **17,0%**) — sudah menguasai **47,1%** pangsa kumulatif, lalu disusul `detik.com` (**12.107** / **7,6%**; kumulatif **54,6%**). Artinya jaringan media daerah/nasional besar mendominasi pasokan berita harian.
4. **Pusat Pemberitaan Daerah (Tab Peta Wilayah):** Tiga kabupaten/kota dengan pemberitaan terbanyak adalah **Kota Malang** (**5.590** artikel), **Kota Medan** (**5.123** artikel), dan **Kota Semarang** (**4.973** artikel), diikuti **Kota Bandung** (**4.850**) dan **Kota Bogor** (**4.599**).
5. **Pola Pengumpulan Data Temporal Tidak Merata:** Grafik *Tren Temporal* menunjukkan kepadatan scrape paling tinggi terjadi pada blok **Okt 2025 – Jan 2026** (105 hari padat) dibandingkan bulan lainnya. Oleh karena itu, modul analitik lanjutan secara otomatis menyeleksi **blok bulan terpadat** (median volume harian ≥10% bulan terpadat) agar model tidak bias oleh hari-hari kosong.
6. **Evaluasi Peramalan Volume Harian (Tab Analitik Lanjutan):** Model regresi fitur lag (`lag-1`, `lag-7`, rata-rata 7 hari) dengan split kronologis 80/20 (**78 hari latih / 20 hari uji**) menghasilkan **RMSE 3.641,9**, **MAE 3.013,6**, dan **sMAPE 52,7%** pada seluruh portal (dan **RMSE 448,3**, **MAE 401,1**, **sMAPE 51,7%** pada subset 20 portal teratas). Galat relatif yang masih tinggi disebabkan tren lonjakan tajam akhir 2025 → awal 2026; metrik ini dilaporkan apa adanya sebagai keterbatasan model linear sederhana.
7. **Deteksi Hari Anomali (Isolation Forest):** Dengan fitur `volume` harian dan `z-score` robust (berbasis median-7 & MAD), model mendeteksi **3 hari anomali** terhadap 3 hari label pembanding pada 105 hari padat dengan **Precision 0,67 · Recall 0,67 · F1 0,67** (2 dari 3 lonjakan paling ekstrem cocok dengan ambang z-score adaptif).

---

## Etika Data dan UU PDP

Dataset ini berisi **artikel berita publik** yang sudah dipublikasikan terbuka, bukan data pribadi yang dikumpulkan secara tertutup. Meskipun demikian, pemrosesannya tetap memperhatikan prinsip **UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP)** karena teks berita dapat memuat nama, jabatan, lokasi, atau pernyataan individu.

| Aspek | Penerapan di Proyek Ini |
|-------|--------------------------|
| **Dasar pemrosesan** | Data berasal dari dataset publik terbuka di HuggingFace Datasets; tidak ada scraping di balik login/paywall dan tidak ada crawling ulang portal berita. |
| **Minimalisasi data** | Dashboard hanya menarik 4 kolom agregasi ringan (`news_date`, `news_title`, `news_hostname`, `news_kabkot`); kolom `news_author` dan `news_text` tidak diproses di runtime dashboard dan tidak dipakai untuk profil individu. |
| **Tujuan & agregasi** | Seluruh visualisasi menyajikan statistik agregat tingkat isu, portal, dan kabupaten/kota untuk tujuan akademik (Tugas 2 Analisis Big Data), bukan profiling atau pengambilan keputusan otomatis terhadap individu. |
| **Risiko & mitigasi** | Risiko misatribusi isu dari klasifikasi berbasis kata kunci dimitigasi dengan menyatakan secara eksplisit keterbatasan metode di dashboard dan README; tidak ada skor atau penilaian terhadap tokoh/individu tertentu. |
| **Keamanan & kredensial** | Tidak ada token/rahasia di repositori maupun Docker image (`.hf_token`, `.env`, `.streamlit/secrets.toml` masuk `.gitignore` dan `.dockerignore`). |
| **Atribusi & hak subjek** | Sumber penerbit (`news_hostname`) dicantumkan apa adanya; artikel asli tetap milik penerbit masing-masing dan permintaan penghapusan data tunduk pada sumber dataset asli. |

---

## Penilaian

Tugas 2 menghasilkan **dua nilai per mahasiswa**: **Sub-CPMK 3** (analitik skala besar, model, dan evaluasi) dan **Sub-CPMK 4** (data app, deployment, Docker, dan etika data). Setiap nilai dihitung dari tiga komponen:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Penjelasan Anda sendiri di video tentang bagian yang Anda kerjakan |

### Produk Tim (40%)

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Skala data | 3 | 50% | Dataset > 1 juta baris atau > 500 MB, terverifikasi lewat tautan HF Datasets |
| Relevansi & insight | 3 | 50% | `docs/architecture.md` terisi; minimal 5 butir di bagian **Insight Utama** |
| Dashboard live & berfungsi | 4 | 40% | URL `*.streamlit.app` di README bisa dibuka; semua filter dan grafik berjalan saat dicoba dosen di masa penilaian |
| Video presentasi & demo | 4 | 35% | Video 3–4 menit sesuai isi wajib di bagian **Video Presentasi** di bawah |
| Etika data & UU PDP | 4 | 25% | Bagian **Etika Data dan UU PDP** di README: risiko data pribadi dan cara melindunginya |

### Video Presentasi

Presentasi **seluruhnya berupa video rekaman** berdurasi **3–4 menit**; tidak ada presentasi di kelas. Diunggah ke YouTube (*unlisted*) atau Google Drive publik lalu dicantumkan di **Tautan Produk Data**. Panduan lengkap skrip rekam ada di [`PRESENTASI.md`](PRESENTASI.md).

| Perkiraan waktu | Segmen | Penyaji | Wajib terlihat |
|---|---|---|---|
| 0:00–0:20 | Pembuka | Mahasiswa | Identitas, pertanyaan bisnis, sumber dan skala data (jumlah baris, ukuran) |
| 0:20–1:00 | Pipeline data | Data Backend | Alur data mentah → Parquet → HF Datasets, contoh query DuckDB, model dan metrik evaluasi |
| 1:00–2:30 | Demo dashboard | Aplikasi Frontend | Dibuka dari URL `*.streamlit.app` (bukan localhost), memakai filter, KPI dan grafik, **2–3 insight utama beserta angkanya** |
| 2:30–3:10 | Repo dan deploy | Maintainer | PR/alur Git, CI hijau, proteksi `main`, redeploy otomatis setelah merge, cron keep-alive, rilis `v1.0` |
| 3:10–3:40 | Etika dan penutup | Mahasiswa | Risiko data pribadi dan UU PDP, keterbatasan analisis, kesimpulan |

### Rubrik Peran (50%)

Mahasiswa yang mengerjakan sendiri memegang ketiga peran (**Data Backend**, **Aplikasi Frontend**, dan **Repo & Deploy Maintainer**) sebagaimana tercantum di [`identitas.md`](identitas.md) dan template upstream [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026).

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Google Gemini
- **Komponen mana yang dibantu AI:** Diskusi perencanaan arsitektur, penyusunan kueri DuckDB berparameter, penulisan unit test `pytest`, penyelarasan dokumentasi dengan template upstream, serta penyusunan skrip video presentasi.
- **Komitmen:** Saya memahami sepenuhnya setiap bagian kode, pipeline data, model analitik, dan keputusan teknis dalam proyek ini, serta bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi.
