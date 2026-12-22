# Dokumen Arsitektur & Overview Produk Data (Final)

**Mata Kuliah:** Analisis Big Data
**Nama:** Muhammad Althof Taqiyyuddin (202310370311023)
**Akun GitHub:** `@malthoft`
**Topik / Judul Produk Data:** Dashboard Analitik Isu Nasional Indonesia (Berita Politik & Bencana)

---

## 1. Tujuan & Problem Statement

### 1.1 Latar Belakang

Setiap hari ribuan artikel berita nasional terbit di ribuan portal Indonesia, membahas isu politik, pemerintahan, ekonomi daerah, kriminalitas, hingga bencana alam. Volume ini jauh melampaui kemampuan pembaca biasa untuk mengikuti secara manual. Informasi penting — misalnya lonjakan pemberitaan bencana di satu kota, konsentrasi portal penerbit, atau hari anomali lonjakan berita — terkubur di bawah ratusan ribu artikel lain.

### 1.2 Tujuan Produk Data

Membangun **dashboard analitik interaktif** berbasis web di atas **640.000 artikel (542,4 MB)** agar pengguna dapat mengeksplorasi pola pemberitaan berdasarkan waktu, wilayah, jenis isu, dan portal secara cepat tanpa menulis kueri SQL sendiri. Dashboard menjawab empat pertanyaan analitik utama:

1. **Kapan** volume pemberitaan naik/turun, dan kapan terjadi lonjakan nyata dibandingkan tren rata-rata bergerak 7 hari (MA-7)?
2. **Apa** komposisi jenis isu nasional dan seberapa terkonsentrasi distribusi penerbit (kurva Pareto portal)?
3. **Di mana** kabupaten/kota dengan intensitas pemberitaan tertinggi?
4. **Bagaimana** proyeksi volume jangka pendek dan hari mana saja yang terdeteksi sebagai **anomali** secara statistik/ML?

### 1.3 Target Pengguna

- **Analis media & peneliti komunikasi** — mengamati pola pemberitaan lintas wilayah dan portal.
- **Jurnalis & redaksi** — memantau isu yang sedang menguat di daerah tertentu.
- **Pemangku kebijakan daerah** — melihat frekuensi liputan terhadap kabupaten/kota masing-masing.
- **Mahasiswa & masyarakat umum** — menjelajahi lanskap berita nasional secara transparan.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | Indonesian Political News Clean |
| **Sumber Resmi** | <https://huggingface.co/datasets/ardimardiana/indonesian-political-news-clean> |
| **Dataset Olahan (HF Datasets)** | <https://huggingface.co/datasets/althof/tugas2-data> |
| **URI DuckDB Remote** | `hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet` |
| **Format Bersih** | Parquet (ZSTD) — `data/processed/berita_politik_640rb.parquet` (lokal, di-gitignore) |
| **Ukuran Data** | **542,4 MB**, **640.000 baris** (memenuhi syarat >500 MB) |
| **Baris Valid** | **622.433** (2024–2026) · **622.273** pada rentang default 2025–2026 |
| **Kolom Kunci** | `news_title`, `news_hostname`, `news_date`, `news_kabkot` |

> **Catatan kualitas data (`news_intent`):** Kolom `news_intent` dari sumber asli berupa string JSON bertingkat yang rusak (638.656 nilai unik) sehingga **tidak dipakai**. Kategori isu dibangun ulang secara deterministik melalui pencocokan kata kunci pada `news_title` menjadi 6 kategori (`Bencana`, `Politik`, `Kriminal`, `Ekonomi/APBD`, `Olahraga`, `Sosial/Budaya`) + `Lainnya`.

---

## 3. Diagram Arsitektur Data & Aliran Informasi

### 3.1 Arsitektur Lapisan

```text
┌──────────────────────────────────────────────────────────────────────┐
│  LAPISAN DATA                                                        │
│  Parquet Olahan: 640.000 baris / 542,4 MB (ZSTD)                     │
│  • Cloud/Docker : hf://datasets/althof/tugas2-data/...parquet        │
│  • Lokal (dev)  : data/processed/berita_politik_640rb.parquet        │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ DuckDB read_parquet(?) + column pruning
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│  LAPISAN ANALITIK — DuckDB In-Process (src/queries.py & analitik.py) │
│  • Materialisasi 6 kolom ringan (tanpa news_text 500 MB) → ~115 MB   │
│  • Kueri SQL berparameter (?) untuk KPI, tren, isu, Pareto, wilayah  │
│  • Model ML: Regresi Lag (peramalan) + Isolation Forest (anomali)    │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ DataFrame Polars (ringkasan kecil)
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│  LAPISAN CACHE — Streamlit @st.cache_resource / @st.cache_data       │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│  LAPISAN UI — Streamlit + Plotly (app.py)                            │
│  Sidebar filter (st.form) → 4 KPI + 5 Tab + Narasi Insight + CSV     │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ Auto-deploy dari branch main
                                   ▼
         Streamlit Community Cloud (https://althof-tugas2-abd-2026.streamlit.app)
         + GitHub Actions: CI lint/pytest & Cron Keep-Alive tiap 6 jam
```

### 3.2 Aliran Data & CI/CD Ringkas

```mermaid
flowchart TD
    A[Parquet 640rb / 542 MB<br/>HF Datasets hf:// atau Lokal] -->|DuckDB read_parquet + column pruning| B[DuckDB In-Process<br/>src/queries.py]
    B -->|SQL berparameter ?| C[Agregasi KPI, Tren, Isu, Pareto, Wilayah]
    B -->|Deret Harian Padat| D[Analitik Lanjutan<br/>src/analitik.py]
    C -->|DataFrame Polars Ringkas| E[Streamlit Cache Layer]
    D -->|Metrik Evaluasi & Prediksi| E
    E --> F[Streamlit UI: 4 KPI + 5 Tab + Narasi Insight]
    F --> G[Streamlit Community Cloud<br/>Auto-deploy dari main]
    H[GitHub Actions Cron 6 Jam<br/>Playwright Headless] -->|Jaga App Tetap Aktif| G
```

### 3.3 Strategi Hemat Memori (Penting untuk Batas ~1 GB Streamlit Cloud)

1. **Parquet Column Pruning via `hf://`:** Kolom `news_text` menyumbang ~500 MB dari total 542 MB file Parquet. `src/queries.py::buat_koneksi()` hanya menarik 4 kolom ringan (`news_date`, `news_title`, `news_hostname`, `news_kabkot`), menghitung `panjang_judul` dan kategori `isu` satu kali, lalu menyimpannya ke tabel DuckDB in-memory (~115 MB RAM, muat awal ~4 detik dari `hf://`).
2. **Kueri Berparameter (`?`):** Seluruh filter wilayah, isu, portal, dan rentang tanggal disuntikkan melalui placeholder `?` di `con.execute(sql, params)` sehingga aman dari SQL injection dan bersih.
3. **Pemisahan Cache Streamlit:**
   - `@st.cache_resource` membungkus koneksi & tabel in-memory DuckDB (dieksekusi sekali per proses server).
   - `@st.cache_data(ttl="1h")` membungkus hasil agregasi dashboard dan hasil pelatihan model per kombinasi filter.
   - `st.form` di sidebar mencegah eksekusi ulang pada setiap perubahan satu widget sebelum pengguna menekan **Terapkan Filter**.

---

## 4. Cara Menjalankan Aplikasi

### 4.1 Menjalankan Lokal (Python)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Jika `data/processed/berita_politik_640rb.parquet` tidak ada secara lokal, DuckDB otomatis membacanya dari `hf://datasets/althof/tugas2-data/berita_politik_640rb.parquet`. Untuk membangun ulang berkas lokal dari sumber mentah, jalankan `python src/download_dataset.py`.

### 4.2 Menjalankan dengan Docker (Bukti Reprodusibilitas)

```bash
docker build -t dashboard-tugas2 .
docker run --rm -p 8501:8501 dashboard-tugas2
```

### 4.3 Deployment ke Streamlit Community Cloud

Panduan lengkap ada di [`docs/tutorial_deploy.md`](tutorial_deploy.md) dan [`PANDUAN_DEPLOY.md`](../PANDUAN_DEPLOY.md). Streamlit Community Cloud membangun environment dari `requirements.txt` (bukan `Dockerfile`) dan melakukan redeploy otomatis setiap kali `main` diperbarui.

---

## 5. Desain Tampilan Dashboard (Implementasi `app.py`)

Dashboard menampilkan **4 KPI** di bagian atas (*Total Artikel*, *Rata-rata Panjang Judul*, *Portal Aktif*, *Wilayah Aktif*), **5 filter interaktif** di sidebar (`st.form`), dan **5 tab** dengan narasi insight pada tiap bagian:

1. **📈 Tren Temporal:** Line chart volume per periode (`harian`/`mingguan`/`bulanan`) + rata-rata bergerak 7 periode (`MA-7`) dengan *range slider* dan narasi tren/puncak.
2. **📊 Distribusi & Komposisi:** Horizontal bar chart & donut/pie chart komposisi 7 kategori isu + kurva Pareto 20 portal penerbit teratas beserta persentase kumulatif dan narasi dominasi isu & portal.
3. **🗺️ Peta Wilayah:** Horizontal bar chart 20 kabupaten/kota dengan jumlah pemberitaan terbanyak beserta narasi sebaran geografis.
4. **🤖 Analitik Lanjutan:**
   - **Peramalan Volume Harian:** Regresi linear fitur lag (`lag-1`, `lag-7`, rata-rata 7 hari) pada blok kalender terpadat dengan split kronologis 80/20, dievaluasi dengan **RMSE**, **MAE**, **sMAPE**, grafik Aktual vs Prediksi, dan baseline ramalan 7 hari ke depan.
   - **Deteksi Hari Anomali:** Isolation Forest 2 fitur (`volume`, `z` robust median-7/MAD) dibandingkan terhadap label pembanding `|z| ≥ ambang`, menampilkan metrik **Precision**, **Recall**, **F1**, scatter titik anomali, expander tabel anomali, serta catatan interpretasi jujur.
5. **📋 Tabel Data:** Tabel 1.000 artikel dengan judul terpanjang pada filter aktif lengkap dengan tombol unduh CSV.

---

## 6. Peran & Tanggung Jawab

Proyek dikerjakan secara **individu**, sehingga seluruh peran dipegang satu mahasiswa:

| Mahasiswa | Peran | Tanggung Jawab |
|-----------|-------|----------------|
| Muhammad Althof Taqiyyuddin (`@malthoft`) | Data Backend + Aplikasi Frontend + Repo & Deploy Maintainer | Pipeline data & publikasi HF Datasets, query engine DuckDB berparameter (`src/queries.py`), model analitik (`src/analitik.py`), unit test (`tests/test_queries.py`), antarmuka Streamlit + Plotly (`app.py`), CI/CD, Docker, cron keep-alive, dan deployment Streamlit Community Cloud |
