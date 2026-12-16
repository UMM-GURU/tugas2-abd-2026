---
title: Dashboard Analitik Isu Nasional Indonesia
emoji: 📰
colorFrom: blue
colorTo: green
sdk: streamlit
app_port: 8501
pinned: false
---

# Tugas 2: Data Product — Dashboard Analitik Isu Nasional Indonesia

Data product individu untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika).
Dashboard interaktif berbasis Streamlit untuk menjelajah **isu nasional Indonesia** dari ribuan portal berita (2024–2026).

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Nama** | Muhammad Althof Taqiyyuddin |
| **NIM** | 202310370311023 |
| **GitHub** | [@malthoft](https://github.com/malthoft) |
| **Tipe Tugas** | Individu |
| **Dataset** | Indonesian News (dipakai ulang dari Tugas 1) |
| **Bobot Penilaian** | 30% dari Nilai Akhir Mata Kuliah (Sub-CPMK 3 & 4) |

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** `https://malthoft-tugas2-abd-2026.streamlit.app`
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

## Cara Menjalankan

### 1. Menjalankan Lokal (Python)
```bash
pip install -r requirements.txt
python src/download_dataset.py     # unduh + susun Parquet bersih (542 MB, sekali saja)
streamlit run app.py
```
Buka `http://localhost:8501`

### 2. Deploy ke Streamlit Community Cloud

Panduan langkah demi langkah ada di [`PANDUAN_DEPLOY.md`](PANDUAN_DEPLOY.md). Ringkas: buka [share.streamlit.io](https://share.streamlit.io/), login dengan GitHub, klik **New app**, pilih repo ini (`malthoft/tugas2-abd-2026`), branch `main`, main file `app.py`, lalu **Deploy**. Berkas Parquet bersih **tidak ikut repo** (di-gitignore, 542 MB) dan **diunduh otomatis** dari HuggingFace Datasets saat aplikasi pertama berjalan (lihat `pipeline.py::_pastikan_parquet`).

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

## Struktur Folder

```text
.
├── .github/workflows/lint_check.yml  # GitHub Actions: compile + ruff + cek dok
├── .streamlit/config.toml            # Konfigurasi tema Streamlit
├── data/
│   └── README.md                     # Panduan dataset (data besar di-gitignore)
├── docs/
│   └── architecture.md               # Arsitektur & overview produk data
├── src/
│   ├── download_dataset.py           # Unduh + susun Parquet bersih
│   ├── pipeline.py                   # Loader, classifier isu, query DuckDB
│   ├── analitik.py                   # Peramalan volume + deteksi anomali
│   └── utils.py                      # Utilitas format angka
├── app.py                            # Aplikasi Streamlit utama
├── identitas.md                      # Nama, NIM, akun GitHub
├── requirements.txt                  # Daftar pustaka Python
├── PANDUAN_DEPLOY.md                 # Langkah deploy ke Streamlit Community Cloud
└── README.md                         # Laporan utama proyek
```

---

## Hasil Temuan Utama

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

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI (ChatGPT / Claude / Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Google Gemini
- **Komponen mana yang dibantu AI:** Gemini digunakan sebagai alat bantu diskusi pada tahap perencanaan — memberikan gambaran langkah-langkah pengerjaan, urutan milestone, dan pilihan pustaka yang umum dipakai. Rancangan, penulisan kode, pembersihan data, pengujian, dan penyusunan laporan sepenuhnya dikerjakan sendiri oleh saya; AI hanya membantu menjelaskan langkah-langkahnya.
- **Komitmen:** Saya memahami sepenuhnya setiap bagian kode dan keputusan teknis dalam proyek ini, serta bertanggung jawab penuh atas integritas dan fungsionalitas aplikasi saat evaluasi/presentasi.
