# NUSA DATA — Indonesia Population Analytics Dashboard

**NUSA DATA** merupakan aplikasi dashboard analitik interaktif untuk mengeksplorasi distribusi dan perubahan populasi Indonesia berdasarkan data spasial WorldPop periode 2010, 2015, dan 2020.

Proyek ini menggunakan Python, Streamlit, DuckDB, Polars, dan Plotly untuk mengolah, menganalisis, serta memvisualisasikan data populasi Indonesia.
---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Tipe Tugas** | Kelompok (2–3 Mahasiswa) |
| **Diumumkan** | Pertemuan 8 (Phase 1); repositori dibagikan Pertemuan 9 |
| **Platform Pengumpulan** | GitHub (fork dari [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026)) & Streamlit Community Cloud |
| **Bobot Penilaian** | 30% dari Nilai Akhir Mata Kuliah (Sub-CPMK 3 dan 4) |
| **Deadline Final** | Minggu 14 |

---

## Jenis dan Skala Data

Proyek NUSA DATA menggunakan data populasi spasial Indonesia dari WorldPop.

| Informasi | Keterangan |
|---|---|
| Nama dataset | Indonesia 100m Population (WorldPop) |
| Sumber | WorldPop, University of Southampton |
| Periode | 2010, 2015, dan 2020 |
| Format data mentah | GeoTIFF |
| Resolusi spasial | Sekitar 100 meter |
| Tipe nilai | Float32 |
| Sistem koordinat | WGS84 |
| Ukuran data mentah | Sekitar 881 MB per tahun atau 2,64 GB untuk tiga periode |
| Format data olahan | Parquet |
| Jumlah baris data olahan | 10.992 baris |
| Jumlah kolom | 8 kolom |

Data mentah diproses menjadi data agregasi berdasarkan grid spasial menggunakan Python, Rasterio, Polars, dan DuckDB. Hasil pemrosesan disimpan dalam format Parquet agar lebih efisien untuk analisis dan pembacaan dashboard.

**Catatan skala dataset:** Dataset mentah WorldPop yang dipublikasikan di Hugging Face terdiri atas tiga file GeoTIFF tahun 2010, 2015, dan 2020 dengan total ukuran sekitar 2,77 GB, sehingga memenuhi persyaratan ukuran dataset lebih dari 500 MB. File Parquet hasil pengolahan berisi 10.992 baris dan digunakan sebagai sumber data dashboard.

Sumber resmi: [WorldPop - Indonesia 100m Population](https://hub.worldpop.org/doi/10.5258/SOTON/WP00114).

---

## Tahapan Pengembangan Proyek

Pengembangan NUSA DATA dilakukan melalui beberapa tahapan:

1. **Perencanaan dan arsitektur:** Menentukan topik analisis populasi, membentuk tim, melengkapi identitas kelompok, dan menyusun arsitektur sistem.
2. **Persiapan dan pemrosesan data:** Mengolah raster WorldPop tahun 2010, 2015, dan 2020 menjadi data agregasi grid dalam format Parquet.
3. **Pengembangan backend:** Membuat pipeline pemrosesan dan query analitik menggunakan Polars dan DuckDB.
4. **Pengembangan dashboard:** Membangun aplikasi interaktif menggunakan Streamlit dan Plotly.
5. **Pengujian dan deployment:** Melakukan pengujian fungsi, menjalankan pemeriksaan otomatis melalui GitHub Actions, dan menerbitkan dashboard.
6. **Dokumentasi dan presentasi:** Melengkapi README, dokumentasi arsitektur, serta video demonstrasi aplikasi.

---

## Repository dan Teknologi

Repository utama proyek: [SYIFASATRIO/tugas2-abd-2026](https://github.com/SYIFASATRIO/tugas2-abd-2026).

Teknologi yang digunakan:

- **Python:** Bahasa pemrograman utama.
- **Rasterio:** Membaca dan memproses data raster GeoTIFF.
- **Polars:** Pengolahan data secara efisien.
- **DuckDB:** Mesin query dan analisis data.
- **Parquet:** Format penyimpanan data hasil pemrosesan.
- **Streamlit:** Pengembangan dashboard interaktif.
- **Plotly:** Pembuatan visualisasi data.
- **GitHub Actions:** Otomatisasi pemeriksaan dan pengujian.
- **Hugging Face Datasets:** Publikasi dataset hasil pengolahan.

---

## Anggota Kelompok dan Peran

| No. | Nama | Peran | Wilayah Kerja |
|---|---|---|---|
| 1 | Syifa Satrio Adji | Data Backend + Repo & Deploy Maintainer | `src/`, `tests/`, `data/README.md`, `.github/`, `Dockerfile`, `requirements.txt`, `README.md` |
| 2 | Viko Novandini | Aplikasi Frontend | `app.py`, tampilan dashboard, visualisasi dan interaktivitas |

Informasi nama, NIM, dan akun GitHub lengkap dapat dilihat pada file [identitas.md](identitas.md).
## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** https://6zndmyyulafbd5fz24v3fr.streamlit.app/
- **Dataset Olahan (Hugging Face Datasets):** https://huggingface.co/datasets/SYIFASATRIO/nusa-data-population-indonesia
- **Video Demo (3–5 Menit):** Akan ditambahkan setelah video demo selesai dibuat.
---

## Sumber Dataset

- **Nama Dataset:** Indonesia 100m Population (WorldPop)
- **Sumber:** WorldPop, University of Southampton
- **Periode:** 2010, 2015, dan 2020
- **Format Data Mentah:** GeoTIFF
- **Resolusi Spasial:** Sekitar 100 meter
- **Sistem Koordinat:** WGS84
- **Sumber Resmi:** https://hub.worldpop.org/doi/10.5258/SOTON/WP00114
- **Dataset Olahan:** Hugging Face Datasets NUSA DATA.


## Prasyarat dan Menjalankan Dashboard Secara Lokal

### 1. Menjalankan Langsung dengan Python (Lokal)
```bash
pip install -r requirements.txt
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

Langkah lengkap ada di **[`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)**. Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos + review──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                          │
                                         dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

Streamlit Community Cloud **tidak memakai Docker**: environment dibangun dari `requirements.txt` (dan `packages.txt` untuk paket sistem). `Dockerfile` tetap dipertahankan untuk menjalankan dashboard secara lokal dan dinilai sebagai bukti reprodusibilitas.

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
├── data/
│   └── README.md                # Petunjuk pengunduhan dataset besar
├── docs/
│   ├── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
│   └── tutorial_deploy.md       # Tutorial deploy & CI/CD (Phase 3)
├── src/
│   └── queries.py               # Modul kueri DuckDB dan transformasi Polars
├── tests/
│   └── test_queries.py          # Test otomatis (pytest), dijalankan CI
├── app.py                       # Skrip utama aplikasi Streamlit
├── Dockerfile                   # Container untuk menjalankan lokal (bukan untuk deploy)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran anggota
├── requirements.txt             # Daftar pustaka Python (juga dipakai Streamlit Community Cloud)
└── README.md                    # Laporan utama proyek tim
```

---
## Insight Utama

Berdasarkan hasil pengolahan dataset WorldPop Indonesia tahun 2010, 2015, dan 2020, diperoleh lima insight berikut.

### 1. Pertumbuhan Estimasi Populasi

Estimasi total populasi meningkat dari sekitar 239,87 juta pada 2010 menjadi 262,57 juta pada 2020, atau tumbuh sekitar 9,46%.

| Tahun | Estimasi Total Populasi |
|---|---:|
| 2010 | 239.871.020 |
| 2015 | 251.880.013 |
| 2020 | 262.568.978 |
### 2. Perlambatan Laju Pertumbuhan

Pertumbuhan estimasi populasi pada periode 2010–2015 sekitar 5,01%, sedangkan pada periode 2015–2020 sekitar 4,24%. Hal ini menunjukkan bahwa persentase pertumbuhan pada periode kedua lebih rendah.

### 3. Konsentrasi Estimasi Populasi pada Grid Tertinggi

Pada 2020, grid dengan estimasi populasi tertinggi memiliki nilai sekitar 13,69 juta. Grid tersebut berada di sekitar koordinat 106,855828 BT dan -6,217378 LS. Nilai ini lebih dari dua kali grid tertinggi kedua yang memiliki sekitar 6,39 juta.

### 4. Distribusi Populasi Antargrid

Dari 3.664 grid pada 2020, sebanyak 3.450 grid (94,16%) memiliki estimasi populasi minimal 100 berdasarkan kategori yang digunakan dalam analisis. Sebanyak 214 grid lainnya memiliki nilai di bawah 100. Hasil ini menunjukkan distribusi estimasi populasi yang tidak merata antargrid.

### 5. Deteksi Nilai Ekstrem Menggunakan IQR

Metode Interquartile Range (IQR) mendeteksi 477 grid atau sekitar 13,02% dari total grid tahun 2020 sebagai nilai ekstrem. Nilai tersebut perlu ditinjau lebih lanjut dan tidak otomatis menunjukkan kesalahan data.

**Catatan:** Seluruh angka merupakan hasil agregasi dan analisis estimasi populasi WorldPop, bukan angka resmi hasil sensus penduduk. Hasil juga dipengaruhi oleh metode pembentukan grid dan agregasi data.
## Etika Data dan UU PDP

Dataset yang digunakan dalam proyek NUSA DATA berasal dari WorldPop dan berisi estimasi jumlah penduduk berbasis raster spasial. Dataset ini merupakan data agregat dan tidak memuat identitas pribadi seperti nama, NIK, alamat individu, atau nomor telepon.

Meskipun demikian, penggunaan data populasi tetap memiliki risiko, antara lain kesalahan interpretasi distribusi penduduk, ketidakakuratan estimasi pada wilayah tertentu, serta generalisasi kondisi seluruh penduduk berdasarkan data agregat.

Untuk mengurangi risiko tersebut, tim menerapkan langkah-langkah berikut:

1. Menggunakan data agregat populasi, bukan data identitas individu.
2. Tidak menampilkan informasi pribadi atau data yang dapat mengidentifikasi seseorang.
3. Menyertakan sumber dataset WorldPop dan periode data yang digunakan.
4. Menyajikan hasil analisis berdasarkan agregasi wilayah dan menjelaskan keterbatasan data.
5. Menghindari kesimpulan yang tidak didukung oleh data.

Penggunaan dataset memperhatikan prinsip perlindungan data pribadi berdasarkan UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi.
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
| Video demo & presentasi | 4 | 35% | Video 3–5 menit (tautan di README); presentasi tim runtut dan tepat waktu |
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

Kelompok 2 orang: anggota yang merangkap Maintainer dinilai dengan rata-rata rubrik kedua perannya. Mahasiswa yang mengerjakan sendiri memegang ketiga peran.

### Aturan Kontribusi

- Anggota **tanpa commit sendiri** di wilayah perannya mendapat nilai peran 0.
- Kerjakan bertahap: commit sendiri yang hanya tersebar di kurang dari 3 hari mengurangi nilai peran 10 poin.
- Akun GitHub di `identitas.md` harus sama dengan akun yang dipakai untuk commit, karena kontribusi dihitung dari riwayat commit. Pastikan email commit terhubung ke akun GitHub (*Settings → Emails*).
- Baris `identitas.md` yang belum diisi nama dan NIM mengurangi 10 poin di tiap Sub-CPMK.

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI?** Ya.
- **Alat yang digunakan:** ChatGPT.
- **Komponen yang dibantu AI:** Penjelasan dan debugging kode Python, pengembangan kueri DuckDB dan Polars, penyusunan dokumentasi proyek, pemecahan masalah deployment Streamlit, serta penyusunan laporan.
- **Komitmen Tim:** Seluruh anggota tim bertanggung jawab memahami kode yang digunakan, memeriksa hasil analisis, serta memastikan integritas dan fungsionalitas aplikasi saat evaluasi dan presentasi.
