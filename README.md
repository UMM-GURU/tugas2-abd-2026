# Tugas 2: Data Product — Dashboard Analitik Interaktif

Template repositori tim untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika / Sistem Informasi).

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

## Jenis Data

- Data **tabular** (CSV/Parquet), minimal >1 juta baris atau >500 MB, dengan kolom waktu dan kategori/wilayah.
- Data **teks** (ulasan, tweet, berita) boleh, asalkan tiap baris punya metadata (waktu, kategori/wilayah) dan dihitung per dokumen.
- Pemrosesan NLP (sentimen, topik, kata kunci) dilakukan **offline**; dashboard hanya membaca hasilnya dalam Parquet.
- Korpus teks murni tanpa metadata **tidak diterima**.

---

## Tahapan Milestone Pengerjaan (Incremental Milestones)

| Fase | Diberikan | Target Check-in | Deliverable Utama |
|------|:---------:|:---------------:|-------------------|
| **Phase 1: Pitch dan Architecture** | Pertemuan 8 | Pertemuan 10 | Pembentukan tim, fork repositori dan pengisian `identitas.md`, pengajuan proposal topik dan skema arsitektur data di `docs/architecture.md`. |
| **Phase 2: Data Pipeline dan Query Engine** | Pertemuan 10 | Pertemuan 11 | Integrasi DuckDB/Polars backend, skrip ekstraksi data dan caching efisien siap dihubungkan ke Streamlit. |
| **Phase 3: Streamlit UI dan Deploy** | Pertemuan 11 | Pertemuan 12 | Prototype dashboard live di Streamlit Community Cloud, CI hijau di GitHub Actions, pengujian interaktivitas widget dan chart Plotly. |
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video presentasi 3–4 menit, penyelesaian laporan `README.md`. Tautan video dan dashboard di README paling lambat Minggu 14 (lihat **Video Presentasi**). Tidak ada presentasi di kelas. |

---

## Persiapan GitHub

### 1. Fork Repositori Tugas (oleh satu anggota)

Anggota yang berperan **Repo & Deploy Maintainer** melakukan fork repositori berikut ke akun GitHub-nya. Di repo milik akun pribadi, hanya pemilik yang bisa mengatur *Settings* (branch protection, GitHub Actions), jadi pemilik fork sebaiknya sekaligus Maintainer:

https://github.com/UMM-GURU/tugas2-abd-2026

1. Login ke GitHub dan buka repositori di atas.
2. Klik tombol **Fork** di pojok kanan atas.
3. Hasil fork akan berada di `https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026`.

### 2. Tambahkan Anggota Lain sebagai Collaborator

Pada repositori hasil fork, buka **Settings → Collaborators → Add people**, lalu undang akun GitHub anggota lain. Setiap anggota wajib menerima undangan tersebut agar dapat melakukan push.

### 3. Clone Repositori

Setiap anggota melakukan clone repositori hasil fork milik ketua:

```bash
git clone https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026.git
cd tugas2-abd-2026
```

### 4. Isi `identitas.md`

Isi nama, NIM, dan akun GitHub seluruh anggota pada file [`identitas.md`](identitas.md), lalu commit dan push sebagai commit pertama kelompok:

```bash
git add identitas.md
git commit -m "Isi identitas kelompok"
git push origin main
```

Kontribusi setiap anggota dinilai dari riwayat commit, jadi pastikan akun GitHub yang dicantumkan sama dengan akun yang digunakan untuk commit.

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Setiap anggota memegang **satu peran**, dan peran itulah dasar nilai perorangan (lihat [Penilaian](#penilaian)).

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | Suryo Wisodono Prayogo (@LeiXuanz1) | **Aplikasi Frontend + Repo & Deploy Maintainer** | `app.py`, `.streamlit/config.toml`; `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, pengaturan repo dan Streamlit Community Cloud |
| 2 | Nawaf Sulaiman Alhunaiti (@Xwafcode) | **Data Backend** | `src/`, `tests/`, `data/README.md`, dataset di HuggingFace Datasets |

Kelompok 2 orang: pemilik fork (@LeiXuanz1) merangkap **Repo & Deploy Maintainer**.

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** https://pantaukemarau.streamlit.app
- **Dataset Olahan (HuggingFace Datasets):** `https://huggingface.co/datasets/[username_hf]/agroklimat-indonesia` *(diisi setelah dataset diunggah)*
- **Video Presentasi (3–4 Menit):** `https://youtu.be/[video_id]` *(diisi di tahap Final Release, paling lambat Minggu 14)*

Dashboard dikunjungi otomatis setiap 6 jam oleh workflow [`jaga_app_aktif.yml`](.github/workflows/jaga_app_aktif.yml) agar tidak tidur. Jika tetap muncul tombol **"Yes, get this app back up!"**, klik tombol itu dan tunggu kurang dari satu menit.

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

**Prasyarat:** Git dan **Python 3.12** (sama dengan CI, `Dockerfile`, dan Streamlit Community Cloud). Untuk Windows, pakai installer Python 3.12.10, rilis 3.12 terakhir yang menyediakan installer.

### 1. Menjalankan Langsung dengan Python (Lokal)

```bash
git clone https://github.com/LeiXuanz1/tugas2-abd-2026.git
cd tugas2-abd-2026

python -m venv .venv                 # Windows: py -3.12 -m venv .venv
source .venv/bin/activate            # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Akses dashboard di browser melalui `http://localhost:8501`. Data dibaca langsung dari HuggingFace Datasets lewat `hf://`, jadi tidak perlu mengunduh dataset secara manual untuk menjalankan dashboard. Cara menyiapkan dan memproses ulang data ada di [`data/README.md`](data/README.md).

### 2. Menjalankan Test dan Lint (sama dengan CI)

```bash
pip install ruff pytest
python -m pytest -q
ruff check src app.py --select=E9,F63,F7,F82 --output-format=full
```

`pytest` dan `ruff` sengaja tidak dimasukkan ke `requirements.txt` karena hanya dibutuhkan saat pengembangan, bukan oleh dashboard yang berjalan di Streamlit Community Cloud.

### 3. Menjalankan di Lingkungan Docker (bukti reprodusibilitas)

```bash
docker build -t pantaukemarau .
docker run --rm -p 8501:8501 pantaukemarau
```

Buka `http://localhost:8501`. Container membaca data yang sama dari HuggingFace Datasets, sehingga tampilannya sama dengan versi live.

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

Tuliskan minimal 5 temuan yang didukung data dari dashboard (satu butir per temuan, sebutkan angka/grafiknya).

1. [Isi insight 1]

---

## Etika Data dan UU PDP

### Apakah dataset memuat data pribadi

**Tidak.** UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) mengatur data tentang orang perseorangan yang teridentifikasi atau dapat diidentifikasi. Data yang dipakai PantauKemarau tidak menyangkut orang perseorangan:

| Sumber | Isi | Data pribadi |
|--------|-----|:-------------:|
| Nationwide Agroclimatic Dataset for Indonesia (Mendeley Data) | Cuaca harian (hujan, suhu, kelembapan, dll.) di 612 **titik grid**, 2016–2025 | Tidak ada |
| NOAA CPC: indeks ONI dan DMI | Indeks iklim bulanan berskala samudra | Tidak ada |

Tidak ada nama, NIK, alamat, nomor telepon, data lahan milik petani, atau lokasi rumah tangga. Koordinat dalam dataset adalah titik grid cuaca, bukan lokasi orang. Dashboard juga tidak memiliki login, formulir, atau unggah file, sehingga tidak mengumpulkan data pribadi pengunjung.

Karena tidak ada data pribadi yang diproses, kewajiban UU PDP tidak berlaku secara langsung. Tim tetap menerapkan prinsip yang sejalan dengan UU PDP, yaitu transparansi sumber, akurasi, dan pembatasan tujuan, karena dashboard ini dapat memengaruhi keputusan orang lain.

### Risiko dan cara tim menanganinya

| Risiko | Contoh dampak | Penanganan di PantauKemarau |
|--------|---------------|-----------------------------|
| **Prakiraan model dianggap prakiraan resmi** | Petani atau dinas menunda tanam karena prakiraan "di bawah normal" yang ternyata keliru | Tab Prakiraan memuat keterangan bahwa hasil model adalah latihan akademik, menampilkan metrik akurasinya (macro-F1 dibandingkan baseline), dan mengarahkan pengguna ke prakiraan resmi BMKG |
| **Rata-rata provinsi tidak mewakili** | Provinsi dengan sedikit titik grid (DIY 1 titik; Bali dan Banten 2 titik) tampak sama meyakinkannya dengan Kalimantan Barat (48 titik); DKI Jakarta tidak tercakup sama sekali | Jumlah titik grid per wilayah ditampilkan di tabel dan tooltip; ketiadaan DKI Jakarta dijelaskan di dashboard |
| **Data cuaca yang tidak masuk akal** | Suhu maksimum 47,5 °C di Kalimantan Timur ikut memengaruhi rata-rata dan peringkat | Pipeline mengarantina nilai yang melanggar aturan validasi (per nilai, bukan per baris) ke tabel terpisah, sehingga nilai itu tidak ikut dihitung tetapi tetap tercatat |
| **Label wilayah yang keliru** | 2 titik di Kepulauan Aru (Maluku) berlabel pulau "Papua", sehingga agregat per pulau sedikit bergeser | Label diperbaiki di tabel referensi wilayah dan koreksinya didokumentasikan di [`docs/architecture.md`](docs/architecture.md) |
| **Stigma terhadap wilayah** | Wilayah yang ditampilkan "rawan kekeringan" dapat dipersepsikan negatif oleh investor atau pembeli lahan | Narasi dashboard menyebut kondisi sebagai anomali terhadap rata-rata wilayah itu sendiri (persentase terhadap normal), bukan peringkat "wilayah terburuk" |
| **Kebocoran kredensial** | Token HuggingFace yang ter-commit dapat dipakai orang lain untuk mengubah dataset | Dataset HF bersifat publik sehingga dashboard tidak memerlukan token; `.env` dan `.streamlit/secrets.toml` diabaikan Git; token hanya disimpan di komputer anggota atau di GitHub Secrets |
| **Atribusi sumber** | Data dipakai tanpa menyebut pembuatnya | Sumber dataset dan indeks iklim dicantumkan di dashboard dan di [`data/README.md`](data/README.md), sesuai lisensi yang tertera di halaman masing-masing sumber |

---

## Penilaian

Tugas 2 menghasilkan **dua nilai per mahasiswa**: **Sub-CPMK 3** (analitik skala besar, model, dan evaluasi) dan **Sub-CPMK 4** (data app, deployment, Docker, dan etika data). Setiap nilai dihitung dari tiga komponen:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Penjelasan Anda sendiri di video tentang bagian yang Anda kerjakan |

Setiap kriteria dimulai dari 100 dan dikurangi dengan alasan tertulis, seperti Tugas 1. Bobot di tabel berikut adalah bobot di dalam Sub-CPMK yang sama.

### Produk Tim (40%)

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Skala data | 3 | 50% | Dataset > 1 juta baris atau > 500 MB, terverifikasi lewat tautan HF Datasets |
| Relevansi & insight | 3 | 50% | `docs/architecture.md` terisi; minimal 5 butir di bagian **Insight Utama** |
| Dashboard live & berfungsi | 4 | 40% | URL `*.streamlit.app` di README bisa dibuka; semua filter dan grafik berjalan saat dicoba dosen di masa penilaian |
| Video presentasi & demo | 4 | 35% | Video 3–4 menit sesuai isi wajib di bagian **Video Presentasi** di bawah |
| Etika data & UU PDP | 4 | 25% | Bagian **Etika Data dan UU PDP** di README: risiko data pribadi dan cara melindunginya |

### Video Presentasi

Presentasi kelompok **seluruhnya berupa video rekaman** berdurasi **3–4 menit**; tidak ada presentasi di kelas. Unggah ke YouTube (boleh *unlisted*) atau Google Drive yang bisa dibuka siapa saja, lalu cantumkan tautannya di **Tautan Produk Data**. Setiap anggota **tampil dan bersuara** menjelaskan bagian perannya sendiri; penjelasan ini menjadi nilai **Pemahaman perorangan** (anggota yang tidak tampil mendapat 0).

| Perkiraan waktu | Segmen | Penyaji | Wajib terlihat |
|---|---|---|---|
| 0:00–0:20 | Pembuka | bebas | Kelompok dan anggota, pertanyaan bisnis, sumber dan skala data (jumlah baris, ukuran) |
| 0:20–1:00 | Pipeline data | Data Backend | Alur data mentah → Parquet → HF Datasets, contoh query DuckDB, model dan metrik evaluasi (jika ada) |
| 1:00–2:30 | Demo dashboard | Aplikasi Frontend | Dibuka dari URL `*.streamlit.app` (bukan localhost), memakai filter, KPI dan grafik, **2–3 insight utama beserta angkanya** |
| 2:30–3:10 | Repo dan deploy | Maintainer | PR yang di-review, CI hijau, proteksi `main`, redeploy otomatis setelah merge, cron keep-alive, rilis `v1.0` |
| 3:10–3:40 | Etika dan penutup | bebas | Risiko data pribadi dan UU PDP, keterbatasan analisis, kesimpulan |

Nilai video dimulai dari 100 dan dikurangi:

| Temuan | Pengurangan |
|---|---|
| Durasi di luar 3:00–4:15 | −10 |
| Segmen wajib tidak ada | −10 per segmen |
| Demo dari localhost, bukan URL Streamlit Cloud | −15 |
| Insight hanya membaca grafik, tanpa angka dan maknanya | −10 |
| Suara atau tampilan tidak jelas | −5 |
| Tautan tidak ada atau tidak bisa dibuka | nilai video 0 |

Kelompok dengan anggota kurang dari tiga tetap menyajikan semua segmen.

**Dashboard harus tetap live** sampai nilai diumumkan: dosen membuka URL dan mencoba filter serta grafik sendiri (Langkah 8 tutorial menjaga aplikasi tidak tidur).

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

Wajib diisi oleh seluruh kelompok:
- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** Ya
- **Jika Ya, sebutkan alat yang digunakan:** Claude (Anthropic)
- **Komponen mana yang dibantu AI:** Phase 1: verifikasi konteks iklim (koreksi label El Niño 2019 menjadi IOD positif), penyusunan draf `docs/architecture.md` dan `data/README.md`. Semua hasil sudah ditinjau dan disesuaikan oleh anggota kelompok. [Perbarui setiap fase.]
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.
