# Tugas 2: Data Product — Dashboard Analitik Interaktif

Data product individu untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika).
Dashboard interaktif berbasis Streamlit untuk menjelajah **isu nasional Indonesia** dari ribuan portal berita (2024–2026).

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
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video demo 3–5 menit, penyelesaian laporan `README.md`. Presentasi mulai Minggu 12/13, selesai paling lambat Minggu 14. |

---

## Persiapan GitHub

### 1. Fork Repositori Tugas

Anggota yang berperan **Repo & Deploy Maintainer** melakukan fork repositori berikut ke akun GitHub-nya. Di repo milik akun pribadi, hanya pemilik yang bisa mengatur *Settings* (branch protection, GitHub Actions), jadi pemilik fork sebaiknya sekaligus Maintainer:

https://github.com/UMM-GURU/tugas2-abd-2026

1. Login ke GitHub dan buka repositori di atas.
2. Klik tombol **Fork** di pojok kanan atas.
3. Hasil fork berada di `https://github.com/malthoft/tugas2-abd-2026`.

### 2. Tambahkan Anggota Lain sebagai Collaborator

Dikerjakan **individu**, jadi langkah ini tidak berlaku — pemilik fork sekaligus satu-satunya kontributor.

### 3. Clone Repositori

```bash
git clone https://github.com/malthoft/tugas2-abd-2026.git
cd tugas2-abd-2026
```

### 4. Isi `identitas.md`

Isi nama, NIM, dan akun GitHub pada file [`identitas.md`](identitas.md), lalu commit dan push sebagai commit pertama:

```bash
git add identitas.md
git commit -m "Isi identitas mahasiswa"
git push origin main
```

Kontribusi dinilai dari riwayat commit, jadi pastikan akun GitHub yang dicantumkan sama dengan akun yang digunakan untuk commit (email commit terhubung ke akun GitHub, *Settings → Emails*).

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Setiap anggota memegang **satu peran**, dan peran itulah dasar nilai perorangan (lihat [Penilaian](#penilaian)).

Dikerjakan **individu**, sehingga ketiga peran dipegang satu orang.

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | Muhammad Althof Taqiyyuddin (202310370311023) | **Data Backend + Aplikasi Frontend + Repo & Deploy Maintainer** | `src/`, `tests/`, `data/README.md`, `app.py`, `.streamlit/config.toml`, `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, dataset di HuggingFace Datasets |

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** https://tugas2-abd-2026-cubkwpwdw9exbxklfrizu3.streamlit.app/
- **Dataset Olahan (HuggingFace Datasets):** https://huggingface.co/datasets/althof/tugas2-data
- **Video Demo (3–5 Menit):** _[tambahkan tautan setelah direkam]_

---

## Pitch (Ringkas)

> Setiap hari berita Indonesia tersebar di ribuan portal dengan topik berbeda. Tanpa alat bantu, sulit melacak **isu apa yang paling banyak dibahas**, **portal mana yang paling aktif**, dan **isu apa yang paling menguat akhir-akhir ini**. Dashboard ini merangkum 640 ribu artikel berita nasional ke dalam 5 tab interaktif: **Tren Temporal** (volume + rata-rata bergerak 7), **Distribusi & Komposisi** (komposisi isu + Pareto portal), **Peta Wilayah** (20 kab/kota terbanyak), **Analitik Lanjutan** (peramalan volume + deteksi anomali, lengkap dengan metrik RMSE/MAE/sMAPE dan precision/recall/F1), dan **Tabel Data** (sampel + unduh CSV). Dengan filter interaktif (wilayah, isu, portal, rentang tanggal, granularitas harian/mingguan/bulanan), dashboard ini membantu melihat peta isu nasional secara cepat dan terukur.

Baca detail lengkap di [`docs/architecture.md`](docs/architecture.md).

---

## Arsitektur Singkat

```text
Parquet Bersih (640 rb baris)
        │
        ▼
  DuckDB (query SQL in-process)
        │
        ▼
Streamlit UI (5 tab, filter widget, Plotly, unduh CSV)
        │
        ▼
Cache: data/processed/berita_politik_640rb.parquet
```

| Lapisan | Teknologi | Peran |
|---------|-----------|-------|
| Data | Parquet (ZSTD) | 640.000 baris × 10 kolom, 542 MB |
| Query | DuckDB | SQL langsung ke Parquet tanpa server DB |
| Visual | Plotly | Bar / line / pie / choropleth |
| UI | Streamlit | 5 tab, filter interaktif, unduh CSV |

---

## Dataset

| Parameter | Nilai |
|-----------|-------|
| **Sumber** | [ardimardiana/indonesian-political-news-clean](https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean) |
| **Berkas bersih** | `data/processed/berita_politik_640rb.parquet` |
| **Baris** | 640.000 (622.433 valid setelah filter tanggal 2024–2026) |
| **Kolom** | 10 (id, judul, sumber, hostname, tanggal, teks, tags, kabkot, intent) |
| **Ukuran** | ± 542 MB |
| **Rentang tanggal** | 2024 – 2026 (sudah dibersihkan) |

> **Catatan data:** kolom `news_intent` dari sumber asli rusak berformat JSON bertingkat dan **tidak dipakai** sebagai kategori. Kategori isu dibangun sendiri melalui **keyword matching judul** (6 kategori: Bencana, Politik, Kriminal, Ekonomi-APBD, Olahraga, Sosial-Budaya, Lainnya).

### Skema Kolom Utama

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| `news_title` | Utf8 | Judul artikel — dasar keyword matching isu |
| `news_source` | Utf8 | Nama portal berita |
| `news_hostname` | Utf8 | Domain portal |
| `news_date` | Datetime | Tanggal terbit (sudah difilter 2024–2026) |
| `news_text` | Utf8 | Isi artikel bersih |
| `news_kabkot` | Utf8 | Kota/kabupaten pemberitaan — dasar peta |
| `news_tags` | List(Utf8) | Tag asli artikel |

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)
```bash
pip install -r requirements.txt
python src/download_dataset.py     # unduh + susun Parquet bersih (542 MB, sekali saja)
streamlit run app.py
```
Akses dashboard di browser melalui: `http://localhost:8501`

### 2. Menjalankan di Lingkungan Docker (bukti reprodusibilitas)
```bash
docker build -t bigdata-dashboard .
docker run -p 8501:8501 bigdata-dashboard
```

---

## Deploy dan CI/CD

Panduan langkah demi langkah ada di [`PANDUAN_DEPLOY.md`](PANDUAN_DEPLOY.md) dan [`docs/tutorial_deploy.md`](docs/tutorial_deploy.md). Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                │
                                       dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

Buka [share.streamlit.io](https://share.streamlit.io/), login dengan GitHub, klik **New app**, pilih repo ini (`malthoft/tugas2-abd-2026`), branch `main`, main file `app.py`, lalu **Deploy**.

Streamlit Community Cloud **tidak memakai Docker**: environment dibangun dari `requirements.txt`. `Dockerfile` tetap dipertahankan untuk menjalankan dashboard secara lokal dan dinilai sebagai bukti reprodusibilitas. Berkas Parquet bersih **tidak ikut repo** (di-gitignore, 542 MB) dan **diunduh otomatis** dari HuggingFace Datasets saat aplikasi pertama berjalan (lihat `src/pipeline.py::_pastikan_parquet`).

CI (`lint_check.yml`) menjalankan: `compileall` → `ruff` (E9/F63/F7/F82) → `pytest`. Semua hijau di `main`. Workflow `jaga_app_aktif.yml` membuka dashboard tiap 6 jam agar app tidak tidur.

---

## Fitur Dashboard

Dashboard menampilkan **4 KPI** di atas (*Total Artikel · Rata-rata Panjang · Portal Aktif · Wilayah Aktif*) dan **5 tab**:

| Tab | Isi | Visual |
|-----|-----|--------|
| **📈 Tren Temporal** | Volume pemberitaan per periode + rata-rata bergerak 7 | Line chart + range slider |
| **📊 Distribusi & Komposisi** | Komposisi jenis isu + Pareto 20 portal teratas | Bar + Pie + Pareto (% kumulatif) |
| **🗺️ Peta Wilayah** | 20 kab/kota dengan pemberitaan terbanyak | Horizontal bar |
| **🤖 Analitik Lanjutan** | Peramalan volume harian (regresi lag, split 80/20) + deteksi anomali (Isolation Forest) beserta RMSE/MAE/sMAPE dan Precision/Recall/F1 | Line chart prediksi vs aktual + scatter anomali + tabel z-score |
| **📋 Tabel Data** | 1.000 artikel dengan teks terpanjang | Dataframe + tombol unduh CSV |

Filter interaktif di sidebar: **Wilayah Kab/Kota** (top 50), **Jenis Isu**, **Portal Berita** (top 20), **Rentang Tanggal** (Dari–Sampai), dan **Granularitas Tren** (harian/mingguan/bulanan).

---

## Struktur Folder Repositori

```text
.
├── .github/
│   ├── scripts/
│   │   └── bangunkan_app.py     # Membuka dashboard agar tidak tidur (dipakai jaga_app_aktif.yml)
│   └── workflows/
│       ├── lint_check.yml       # CI GitHub Actions: compile, lint, test
│       └── jaga_app_aktif.yml   # Cron setiap 6 jam: jaga dashboard Streamlit tetap aktif
├── .streamlit/
│   └── config.toml              # Konfigurasi tema Streamlit
├── data/
│   └── README.md                # Petunjuk pengunduhan dataset besar
├── docs/
│   ├── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
│   └── tutorial_deploy.md       # Tutorial deploy & CI/CD (Phase 3)
├── src/
│   ├── analitik.py              # Peramalan volume + deteksi anomali
│   ├── download_dataset.py      # Unduh + susun Parquet bersih
│   ├── pipeline.py              # Loader, classifier isu, query DuckDB
│   ├── queries.py               # Modul kueri DuckDB dan transformasi Polars
│   └── utils.py                 # Utilitas format angka
├── tests/
│   └── test_queries.py          # Test otomatis (pytest), dijalankan CI
├── app.py                       # Skrip utama aplikasi Streamlit
├── Dockerfile                   # Container untuk menjalankan lokal (bukan untuk deploy)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran
├── PANDUAN_DEPLOY.md            # Langkah deploy ke Streamlit Community Cloud
├── PRESENTASI.md                # Skenario presentasi & demo
├── requirements.txt             # Daftar pustaka Python (juga dipakai Streamlit Community Cloud)
└── README.md                    # Laporan utama proyek
```

---

## Insight Utama

Berdasarkan rentang default dashboard (1 Jan 2025 – 31 Des 2026):

- **622 ribu** artikel · **4.959** portal · **1.003** wilayah · rata-rata panjang teks **2.003** karakter
- **Distribusi isu** (keyword matching judul): Lainnya 328K · Politik 77K · Ekonomi-APBD 66K · **Bencana 56K** · Kriminal 43K
- **Pareto portal** (pangsa di dalam 20 portal teratas): `rri.co.id` **30,0%** → `tribunnews.com` 17,0% (2 portal = **47,0%** kumulatif) → `detik.com` 7,6%
- **Top wilayah**: Kota Malang (5.590), Kota Medan (5.123), Kota Semarang (4.973)
- **Sebaran waktu tidak merata**: scrape terpadat Okt 2025 – Jan 2026 (±1.400–1.700 artikel/hari); 2026 Feb–Mei tinggal 2–19 ribu artikel/bulan. Karena itu tab **Analitik Lanjutan** memakai *blok terpadat* (bulan dengan median volume harian ≥10% bulan terpadat) agar deret tidak bolong — bukan seluruh rentang tanggal.
- **Peramalan volume harian** (blok padat, 58 hari; regresi lag-1/lag-7/rata-rata-7, split kronologis 80/20): **RMSE 448**, **MAE 401**, **sMAPE 51,7%** pada 11 hari uji. Volume 2025→2026 sedang tren naik tajam sehingga galat relatif masih besar — angka ini dilaporkan apa adanya sebagai batas model, bukan diklaim akurat.
- **Deteksi anomali** (Isolation Forest 2 fitur `volume`+`z`, label pembanding z-score robust median-7/MAD): **Precision 1,00 · Recall 1,00 · F1 1,00**, 2 hari anomali terdeteksi dari 2 label pada data filter default. Pada deret pendek ambang z diturunkan adaptif (kuantil 98%) agar label pembanding tidak kosong.

> Catatan kejujuran: F1 = 1,00 terjadi karena label pembanding dan model sama-sama menandai hari paling ekstrem pada deret pendek (58 hari, 2 label). Angka ini menunjukkan model konsisten dengan definisi anomali yang dipakai, **bukan** bukti generalisasi ke data lain.

---

## Etika Data dan UU PDP

Dataset ini berisi **berita yang sudah dipublikasikan publik**, bukan data pribadi yang dikumpulkan langsung. Meski demikian, pengelolaannya tetap tunduk pada **UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP)** karena artikel berita dapat memuat nama, jabatan, wajah, dan pernyataan individu.

| Aspek | Penerapan di proyek ini |
|-------|--------------------------|
| **Dasar pemrosesan** | Data berasal dari dataset publik yang sudah tersedia terbuka (Hugging Face Datasets); tidak ada pengambilan data di balik login/paywall dan tidak ada crawling ulang terhadap portal. |
| **Minimalisasi data** | Hanya kolom yang dibutuhkan analisis agregat yang dipakai (`judul`, `tanggal`, `hostname`, `kabkot`, `teks`). Metadata pribadi lain tidak diturunkan, tidak digabung, dan tidak dipakai untuk profil individu. |
| **Tujuan pemrosesan** | Statistik agregat tingkat nasional/isu/portal/wilayah untuk keperluan akademik (Tugas 2 Analisis Big Data). Tidak untuk profiling, penargetan, atau keputusan otomatis atas individu. |
| **Hak subjek data** | Data mentah tidak didistribusikan ulang oleh proyek ini; sumber asli dapat diakses lewat tautan dataset. Permintaan koreksi/penghapusan ditangani di tingkat sumber data. |
| **Keamanan** | Tidak ada kredensial, token, atau data pribadi sensitif di repositori (`.hf_token` dan `.env` di-gitignore). Data hanya dibaca, tidak ditulis balik ke sumber. |
| **Keterbatasan** | Klasifikasi isu berbasis kata kunci pada judul dapat salah kategori; angka dashboard adalah perkiraan agregat, bukan klaim faktual tentang individu maupun institusi. |
| **Atribusi** | Setiap grafik menyebut portal (`news_hostname`) dan periode datanya; artikel asli tetap milik penerbit masing-masing. |

---

## Penilaian

Tugas 2 menghasilkan **dua nilai per mahasiswa**: **Sub-CPMK 3** (analitik skala besar, model, dan evaluasi) dan **Sub-CPMK 4** (data app, deployment, Docker, dan etika data). Setiap nilai dihitung dari tiga komponen:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Tanya jawab saat presentasi tentang bagian yang dikerjakan sendiri |

Setiap kriteria dimulai dari 100 dan dikurangi dengan alasan tertulis, seperti Tugas 1. Bobot di tabel berikut adalah bobot di dalam Sub-CPMK yang sama.

### Produk Tim (40%)

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Skala data | 3 | 50% | Dataset > 1 juta baris atau > 500 MB, terverifikasi lewat tautan HF Datasets |
| Relevansi & insight | 3 | 50% | `docs/architecture.md` terisi; minimal 5 butir di bagian **Insight Utama** |
| Dashboard live & berfungsi | 4 | 40% | URL `*.streamlit.app` di README bisa dibuka; semua filter dan grafik berjalan saat demo |
| Video demo & presentasi | 4 | 35% | Video 3–5 menit (tautan di README); presentasi runtut dan tepat waktu |
| Etika data & UU PDP | 4 | 25% | Bagian **Etika Data dan UU PDP** di README: risiko data pribadi dan cara melindunginya |

### Rubrik Peran (50%)

Bukti diambil dari **commit dan pull request akun GitHub Anda sendiri**: baris yang Anda tulis (dilihat dengan `git blame`) di wilayah peran Anda. Pekerjaan anggota lain di wilayah peran Anda tidak dihitung untuk Anda; membantu peran lain boleh, tetapi tidak menggantikan pekerjaan di peran sendiri.

**Data Backend** — wilayah: `src/`, `tests/`, `scripts/`, `notebooks/`, `data/README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Pipeline data skala besar | 3 | 40% | Skrip unduh dan pembersihan yang bisa dijalankan ulang; DuckDB/Polars (bukan Pandas); pemrosesan out-of-core; output Parquet; data besar tidak di-commit |
| Analitik lanjutan & evaluasi model | 3 | 35% | Minimal satu analitik lanjutan (ML, NLP/sentimen, forecasting, clustering, atau deteksi anomali) dengan data latih/uji, metrik evaluasi (F1, RMSE, AUC, dll.), dan strategi hemat memori |
| Kualitas data & test | 3 | 25% | Aturan validasi dan penanganan null/duplikat; minimal 3 test sendiri di `tests/` |
| Query engine untuk dashboard | 4 | 60% | `src/queries.py` dipakai `app.py`: kueri berparameter (`?`), agregasi di DuckDB, data dibaca dari HF Datasets (`hf://`) |
| Dokumentasi & publikasi data | 4 | 40% | `data/README.md` diisi sendiri; Parquet olahan dipublikasikan di HuggingFace Datasets |

**Aplikasi Frontend** — wilayah: `app.py`, `pages/`, `.streamlit/config.toml`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Analisis & narasi insight | 3 | 100% | Minimal 5 narasi insight di dashboard yang menjelaskan grafik dan hasil model |
| Interaktivitas | 4 | 30% | Minimal 3 widget filter; hasil kosong ditangani dengan pesan, bukan error |
| Visualisasi | 4 | 35% | Minimal 6 grafik Plotly/Altair, minimal 3 jenis, dengan judul dan label sumbu |
| Performa & caching | 4 | 20% | `@st.cache_data`/`@st.cache_resource`; data mentah tidak dibaca langsung di aplikasi |
| Tata letak & KPI | 4 | 15% | Kartu KPI (`st.metric`), tab/kolom, filter di sidebar |

**Repo & Deploy Maintainer** — wilayah: `.github/`, `Dockerfile`, `requirements.txt`, `packages.txt`, `README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Reprodusibilitas & pengujian otomatis | 3 | 100% | `requirements.txt` dengan versi; CI menjalankan `pytest` dan hijau di `main`; README menjelaskan cara menjalankan |
| Alur kerja Git & pull request | 4 | 35% | Branch protection + status check wajib di `main`; minimal 5 PR di-merge, mayoritas di-review anggota lain; pesan commit bermakna |
| Deploy & Docker | 4 | 40% | Aplikasi live dari `main` di Streamlit Community Cloud; tidak ada token/rahasia di repo; `Dockerfile` menjalankan Streamlit |
| Dokumentasi & rilis | 4 | 25% | README tanpa isian template, AI disclosure terisi, rilis/tag `v1.0` |

Mahasiswa yang mengerjakan sendiri memegang ketiga peran.

### Aturan Kontribusi

- Anggota **tanpa commit sendiri** di wilayah perannya mendapat nilai peran 0.
- Kerjakan bertahap: commit sendiri yang hanya tersebar di kurang dari 3 hari mengurangi nilai peran 10 poin.
- Akun GitHub di `identitas.md` harus sama dengan akun yang dipakai untuk commit, karena kontribusi dihitung dari riwayat commit. Pastikan email commit terhubung ke akun GitHub (*Settings → Emails*).
- Baris `identitas.md` yang belum diisi nama dan NIM mengurangi 10 poin di tiap Sub-CPMK.

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI (ChatGPT / Claude / Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Google Gemini
- **Komponen mana yang dibantu AI:** Gemini digunakan sebagai alat bantu diskusi pada tahap perencanaan — memberikan gambaran langkah-langkah pengerjaan, urutan milestone, dan pilihan pustaka yang umum dipakai. Rancangan, penulisan kode, pembersihan data, pengujian, dan penyusunan laporan sepenuhnya dikerjakan sendiri oleh saya; AI hanya membantu menjelaskan langkah-langkahnya.
- **Komitmen:** Saya memahami sepenuhnya setiap bagian kode dan keputusan teknis dalam proyek ini, serta bertanggung jawab penuh atas integritas dan fungsionalitas aplikasi saat evaluasi/presentasi.
