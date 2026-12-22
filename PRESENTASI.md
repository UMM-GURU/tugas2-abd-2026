# 🎬 Skrip Video Presentasi & Demo — 3–4 Menit

> Diselaraskan 100% dengan spesifikasi upstream `UMM-GURU/tugas2-abd-2026` (`d1a6e22`).
> Presentasi **seluruhnya berupa video rekaman** berdurasi **3–4 menit** (target ideal **3:35–3:50**; penalti −10 bila di luar `3:00–4:15`). Tidak ada presentasi di kelas.

---

## 📋 Informasi Rekam

| Parameter | Nilai |
|-----------|-------|
| **Durasi target** | **3:35–3:50** (wajib dalam rentang `3:00–4:15`) |
| **URL live** | `https://althof-tugas2-abd-2026.streamlit.app/` (**wajib URL Streamlit Cloud, bukan localhost**) |
| **Repo GitHub** | `https://github.com/malthoft/tugas2-abd-2026` |
| **Dataset HF** | `https://huggingface.co/datasets/althof/tugas2-data` |
| **Unggah ke** | YouTube (*Unlisted*) atau Google Drive (akses publik), lalu tempel tautannya di `README.md` |

### Anggaran Waktu (5 Segmen Wajib Rubrik)

| # | Waktu | Durasi | Segmen Wajib | Layar yang Ditampilkan |
|---|-------|:------:|--------------|------------------------|
| 1 | `0:00–0:20` | 0:20 | **Pembuka** | Halaman `README.md` / judul dashboard live |
| 2 | `0:20–1:00` | 0:40 | **Pipeline data** (Data Backend) | HF Datasets `althof/tugas2-data` → `src/queries.py` (`hf://` & `?`) → `src/analitik.py` |
| 3 | `1:00–2:30` | 1:30 | **Demo dashboard** (Aplikasi Frontend) | URL `https://althof-tugas2-abd-2026.streamlit.app/` (KPI, filter, 5 tab, 3 insight + angka) |
| 4 | `2:30–3:10` | 0:40 | **Repo & deploy** (Maintainer) | GitHub Actions (`Lint and App Validation` & `Jaga Dashboard Tetap Aktif`), branch protection / PR, rilis `v1.0` |
| 5 | `3:10–3:40` | 0:30 | **Etika & penutup** | Bagian *Etika Data & UU PDP* di `README.md` → kembali ke dashboard live |

---

## 🛠️ Persiapan Sebelum Merekam

1. **Buka 4 tab browser sekaligus** (layar penuh `F11`, notifikasi Windows dimatikan):
   - **Tab 1:** `https://althof-tugas2-abd-2026.streamlit.app/` — buka **2–3 menit sebelum rekam** agar koneksi `hf://` dan cache Tab *Analitik Lanjutan* sudah hangat (klik Tab 4 sekali sebelum rekam, lalu kembali ke Tab 1).
   - **Tab 2:** `https://huggingface.co/datasets/althof/tugas2-data` (tunjukkan ukuran file 542 MB).
   - **Tab 3:** `https://github.com/malthoft/tugas2-abd-2026/blob/main/src/queries.py` (siap gulir ke `HF_PARQUET_URL` & kueri berparameter `?`).
   - **Tab 4:** `https://github.com/malthoft/tugas2-abd-2026/actions` (siap tunjukkan CI hijau, cron keep-alive, dan tab *Releases* `v1.0`).
2. Pastikan kamera/wajah (jika menampilkan webcam) dan suara mikrofon jernih (suara/tampilan tidak jelas = −5).
3. Pastikan URL `https://althof-tugas2-abd-2026.streamlit.app/` terlihat jelas di address bar browser (demo dari localhost = −15).

---

## 🎙️ Skrip Narasi & Gerakan Layar

### Segmen 1 — Pembuka (`0:00–0:20`)

**Layar:** Dashboard live di `https://althof-tugas2-abd-2026.streamlit.app/` (address bar terlihat).

> "Assalamualaikum, saya **Muhammad Althof Taqiyyuddin**, NIM **202310370311023**, mengerjakan Tugas 2 Analisis Big Data secara individu.
> Produk data saya adalah **Dashboard Analitik Isu Nasional Indonesia** untuk menjawab isu apa yang paling dominan, portal mana yang menguasai pemberitaan, wilayah mana yang paling sering diliput, serta kapan terjadi anomali.
> Sumbernya dataset berita publik Indonesia berskala **640 ribu baris** berukuran **542,4 megabyte** dalam format Parquet."

---

### Segmen 2 — Pipeline Data (`0:20–1:00`)

**Layar:** Pindah ke **Tab 2 (HF Datasets `althof/tugas2-data`)**, lalu **Tab 3 (`src/queries.py`)**.

> "Untuk pipeline data, sembilan berkas mentah dari HuggingFace disusun ulang lewat `src/download_dataset.py` menjadi satu Parquet terkompresi ZSTD berukuran **542,4 MB** dan dipublikasikan ke **HuggingFace Datasets `althof/tugas2-data`** — tidak di-commit ke Git.
> Di `src/queries.py`, DuckDB membacanya langsung lewat protokol **`hf://`** dengan *column pruning*: hanya menarik 4 kolom ringan tanpa kolom `news_text` 500 MB, sehingga memori di cloud hanya sekitar **115 MB**.
> Semua filter wilayah, isu, portal, dan tanggal memakai **kueri SQL berparameter tanda tanya (`?`)**, dan seluruh kueri serta model diuji otomatis lewat **8 unit test `pytest`** di `tests/test_queries.py`.
> Untuk analitik lanjutan di `src/analitik.py`, saya bangun peramalan volume regresi lag dengan split kronologis 80/20 (dievaluasi **RMSE, MAE, sMAPE**) dan deteksi anomali **Isolation Forest** (dievaluasi **Precision, Recall, F1**)."

---

### Segmen 3 — Demo Dashboard Live (`1:00–2:30`)

**Layar:** Kembali ke **Tab 1 (`https://althof-tugas2-abd-2026.streamlit.app/`)**.

1. **KPI & Tab 1 — Tren Temporal (`1:00–1:25`):**
   > "Ini dashboard live-nya di **Streamlit Community Cloud**. Pada rentang default 2025–2026 tercatat **622,3 ribu artikel valid**, rata-rata panjang judul **86,2 karakter**, dari **4.959 portal** dan **1.003 kabupaten/kota**.
   > Di tab **Tren Temporal**, garis biru muda menunjukkan volume harian dan garis biru tua adalah **MA-7** untuk memisahkan lonjakan nyata dari fluktuasi harian. Di bawah tiap grafik tersedia kotak narasi insight dinamis."

2. **Tab 2 — Distribusi & Komposisi (`1:25–1:45`):**
   *(Klik Tab 2, gulir singkat dari bar/pie isu ke kurva Pareto)*
   > "**Insight pertama**, di antara isu terklasifikasi, **Politik** tertinggi (**77,5 ribu** artikel), disusul **Ekonomi/APBD** (**66,1 ribu**) dan **Bencana** (**56,3 ribu**).
   > **Insight kedua**, pada kurva Pareto 20 portal teratas, dua portal saja — `rri.co.id` (**30%**) dan `tribunnews.com` (**17%**) — sudah menguasai **47,1%** pangsa kumulatif, menandakan pasokan berita nasional sangat terkonsentrasi di jaringan media besar."

3. **Tab 3 — Peta Wilayah & Tab 4 — Analitik Lanjutan (`1:45–2:15`):**
   *(Klik Tab 3 singkat, lalu klik Tab 4)*
   > "**Insight ketiga**, secara geografis tiga kota teratas adalah **Kota Malang (5.590)**, **Kota Medan (5.123)**, dan **Kota Semarang (4.973)**.
   > Di tab **Analitik Lanjutan**, model peramalan pada **105 hari** blok terpadat mencatat **RMSE 3.642**, **MAE 3.014**, dan **sMAPE 52,7%** — angka galat ini saya laporkan apa adanya karena lonjakan tajam akhir 2025. Di bawahnya, **Isolation Forest** mendeteksi **3 hari anomali** dengan **Precision, Recall, dan F1 sebesar 0,67**."

4. **Demo Filter Interaktif & Tab 5 (`2:15–2:30`):**
   *(Di sidebar: ubah Granularitas Tren ke `bulanan` atau pilih 1 isu `Bencana` → klik **Terapkan Filter** → klik Tab 1 / Tab 5 singkat)*
   > "Saat saya filter isu **Bencana** dan klik **Terapkan Filter**, KPI, grafik, dan narasi insight langsung diperbarui cepat berkat DuckDB dan `@st.cache_data`. Di tab **Tabel Data**, pengguna juga bisa mengunduh sampel CSV."

---

### Segmen 4 — Repo & Deploy (`2:30–3:10`)

**Layar:** Pindah ke **Tab 4 (GitHub repo: Actions → Settings/Branch → Releases `v1.0`)**.

> "Dari sisi Maintainer, repositori `malthoft/tugas2-abd-2026` menerapkan alur CI/CD lewat **GitHub Actions**: workflow `Lint and App Validation` menjalankan `compileall`, `ruff`, dan `pytest` dan berstatus **hijau** di branch `main` dengan proteksi branch aktif, sehingga setiap merge otomatis memicu redeploy ke Streamlit Community Cloud.
> Untuk menjaga dashboard tidak tidur selama masa penilaian, workflow terjadwal **`Jaga Dashboard Tetap Aktif`** berjalan setiap **6 jam** memakai Playwright headless. Aplikasi juga dilengkapi `Dockerfile` dan `.dockerignore` sebagai bukti reprodusibilitas lokal, serta sudah dirilis pada tag **`v1.0`**."

---

### Segmen 5 — Etika Data, Keterbatasan & Penutup (`3:10–3:40`)

**Layar:** Gulir ke bagian **Etika Data dan UU PDP** di `README.md`.

> "Terkait **etika data dan UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi**, meski berasal dari berita publik, dashboard menerapkan prinsip minimalisasi data: kolom `news_author` dan `news_text` tidak diproses di runtime, seluruh tampilan berupa statistik agregat tanpa profiling individu, dan tidak ada kredensial atau token di repositori.
> Keterbatasannya, klasifikasi isu masih berbasis kata kunci judul dan cakupan waktu scrape tidak merata antarbulan.
> Kesimpulannya, pipeline DuckDB `hf://` dan Streamlit berhasil menyajikan eksplorasi 640 ribu artikel secara cepat, ringan, dan terbuka. Terima kasih, wassalamualaikum."

---

## ✅ Checklist Anti-Pengurangan Nilai

- [ ] Durasi akhir antara **3:15 – 4:00** (aman dari penalti luar `3:00–4:15`: −10)
- [ ] Semua **5 segmen wajib** tampil lengkap (Pembuka, Pipeline, Demo, Repo/Deploy, Etika/Penutup)
- [ ] Demo dibuka dari **`https://althof-tugas2-abd-2026.streamlit.app/`** (bukan localhost: −15)
- [ ] Minimal 3 insight menyebut **angka spesifik dan maknanya** (bukan sekadar membaca grafik: −10)
- [ ] Suara jernih, resolusi 1080p, teks terbaca jelas (−5 bila buram/bising)
- [ ] Link YouTube *Unlisted* / Google Drive publik sudah ditempel di `README.md` bagian **Tautan Produk Data** dan diuji di mode incognito
