# 🎬 Skrip Presentasi & Panduan Demo — Tugas 2 Dashboard Analitik Isu Nasional

> Panduan lengkap untuk **presentasi / demo 3–5 menit** dashboard live (Streamlit Cloud).
> Bisa dipakai untuk presentasi langsung ATAU rekaman video (OBS Studio / Xbox Game Bar).

---

## 📋 Informasi Rekam

| Parameter | Nilai |
|-----------|-------|
| **Durasi target** | 3–5 menit |
| **URL live** | `https://malthoft-tugas2-abd-2026.streamlit.app/` |
| **Narasi** | Indonesia, santai tapi jelas |
| **Total segmen** | 9 segmen (intro → 5 tab → temuan → penutup) |
| **Halaman tambahan** | [Halaman Live + Repo + Video — lihat README](../README.md#tautan-produk-data) |

---

## 🛠️ Persiapan Sebelum Merekam

### Langkah 1 — Buka dashboard & tunggu data termuat

1. Buka `https://tugas2-abd-2026-cubkwpwdw9exbxklfrizu3.streamlit.app/`.
2. Buka link **±10 menit sebelum** presentasi. Pemuatan pertama mengunduh data
   (542 MB) dari Hugging Face Datasets dan bisa memakan waktu beberapa menit — lakukan ini
   **sebelum** mulai presentasi/rekam supaya tidak memperlihatkan layar loading.
3. Pastikan 4 KPI atas sudah muncul angkanya (bukan "—").

### Langkah 2 — Atur filter default

Set filter sidebar ke kondisi default agar demo bersih:

- **Wilayah Kab/Kota:** kosong (semua)
- **Jenis Isu:** kosong (semua)
- **Portal Berita:** kosong (semua)
- **Rentang Tanggal:** `2025-01-01` s/d `2026-12-31` *(atau nilai maksimum yang tersedia)*
- **Granularitas Tren:** Harian

### Langkah 3 — Siapkan layar & audio

- **Browser:** mode layar penuh (`F11`) agar bersih tanpa tab/toolbar.
- **Zoom:** tekan `Ctrl + Minus` 1–2× bila perlu agar seluruh dashboard terlihat.
- **Audio:** gunakan headset/earphone bawaan mikrofon, ruangan sepi.
- **Rekomendasi:** tutup notifikasi (Windows Focus Assist) supaya tidak muncul popup.

### Langkah 4 — Pilih alat rekam

| Alat | Cara | Catatan |
|------|------|---------|
| **OBS Studio** (disarankan) | Tambah sumber "Display Capture" → Set Source ke layar utama → Klik **Start Recording** | Kualitas terbaik, bisa pilih area |
| **Xbox Game Bar** (cepat) | Tekan `Win + G` → klik ikon rekam (lingkaran) | Bawaan Windows, tanpa install |
| **PowerPoint** (rekor slide) | Insert → Screen Recording → pilih area | Cocok jika ingin langsung jadi slide |

---

## 🎙️ Skrip Narasi & Gerakan Mouse

### Segmen 1 — Pembukaan (± 25 detik)

**Narasi:**
> "Assalamualaikum, nama saya **Muhammad Althof Taqiyyuddin**, NIM **202310370311023**.
> Ini adalah produk data individu saya untuk **Tugas 2** mata kuliah **Analisis Big Data**:
> **Dashboard Analitik Isu Nasional Indonesia** — sebuah dashboard interaktif yang
> menjelajah lebih dari **640 ribu artikel berita** nasional dari **ribuan portal**
> Indonesia yang sudah dideploy live di internet via **Streamlit Community Cloud**."

**Gerakan mouse:** Arahkan kursor ke **judul dashboard** di bagian atas halaman.
Jangan klik apa pun — biarkan halaman statis selama narasi.

---

### Segmen 2 — Problem & Solusi (± 30 detik)

**Narasi:**
> "Setiap hari berita Indonesia tersebar di ribuan portal. Tanpa alat bantu, sulit
> melacak **isu apa yang paling banyak dibahas**, **portal mana yang paling aktif**,
> dan **isu apa yang sedang menguat**. Dashboard ini merangkum 640 ribu artikel ke
> dalam **5 tab interaktif** — Tren Temporal, Distribusi & Komposisi, Peta Wilayah,
> Analitik Lanjutan, dan Tabel Data — dengan filter di sidebar. Semuanya dibangun dengan **Streamlit**
> di atas **DuckDB** yang membaca data Parquet langsung tanpa server database."

**Gerakan mouse:** Gerakkan kursor dari **KPI atas** → turun ke **sidebar filter**
sebelah kiri. Jangan klik dulu — tunjukkan saja.

---

### Segmen 3 — Tab 1: Tren Temporal (± 45 detik)

**Narasi:**
> "Tab pertama, **Tren Temporal**, menampilkan volume pemberitaan per periode.
> Garis biru adalah jumlah artikel, garis oranye adalah **rata-rata bergerak 7** yang
> membantu membedakan lonjakan nyata dari kebisingan harian. Di sini ada **range slider**
> di bawah grafik untuk memperbesar periode tertentu."

**Gerakan mouse:**
1. Klik tab **"📈 Tren Temporal"** (jika belum aktif).
2. Tunggu grafik garis + MA-7 muncul (~2 detik).
3. Gerakkan kursor mengikuti puncak/turunan garis, terutama area dengan MA-7.
4. Tahan sejenak di satu puncak tinggi, katakan: *"Terlihat di sini ada lonjakan
   pemberitaan yang cukup signifikan."*
5. (Opsional, jika sempat) Seret **handle range slider** untuk memperbesar 1 bulan.

**Catatan teknis:** Granularitas **Harian** default. Jika ingin memamerkan granularitas,
ubah radio ke **Mingguan/Bulanan** dan klik **Terapkan Filter** — tapi ini memicu
perhitungan ulang (bisa 10–30 detik). Lebih aman: demo tanpa ubah granularitas.

---

### Segmen 4 — Tab 2: Distribusi & Komposisi (± 45 detik)

**Narasi:**
> "Tab kedua, **Distribusi & Komposisi**, menjawab pertanyaan: isu apa yang paling
> banyak diberitakan, dan portal mana yang paling dominan? Grafik batang menampilkan
> **6 kategori isu** hasil keyword matching judul — dari Bencana, Politik, Kriminal,
> Ekonomi-APBD, Olahraga, hingga Sosial-Budaya. Pie chart di sebelahnya menunjukkan
> proporsi isu. Di bagian bawah ada **kurva Pareto 20 portal teratas** — terlihat
> **rri.co.id** menyumbang sekitar **30%** artikel, disusul tribunnews.com dan detik.com."

**Gerakan mouse:**
1. Klik tab **"📊 Distribusi & Komposisi"**.
2. Tunjuk bar tertinggi (*"Terlihat Lainnya mendominasi, disusul Politik dan Ekonomi-APBD."*).
3. Gerakkan ke **pie chart**, lalu ke **kurva Pareto** di bawah.
4. Arahkan kursor ke bar teratas Pareto, katakan: *"Dua portal teratas saja sudah
   menutup hampir separuh dari seluruh artikel."*

---

### Segmen 5 — Tab 3: Peta Wilayah (± 30 detik)

**Narasi:**
> "Tab ketiga, **Peta Wilayah**, menampilkan **20 kabupaten/kota** dengan pemberitaan
> terbanyak. Terlihat **Kota Malang, Kota Medan, dan Kota Semarang** berada di posisi
> teratas, masing-masing sekitar **5 ribu artikel** dalam rentang default."

**Gerakan mouse:**
1. Klik tab **"🗺️ Peta Wilayah"**.
2. Tunggu bar horizontal muncul (~2 detik).
3. Gerakkan kursor dari bar teratas ke bawah, sebutkan 3 kota teratas.

---

### Segmen 6 — Tab 4: Analitik Lanjutan (± 45 detik)

**Narasi:**
> "Tab keempat ini adalah bagian analitik lanjutan. Di kiri, model **memperkirakan
> volume pemberitaan 7 hari ke depan** dari blok data terpadat — hasilnya dibandingkan
> dengan baseline naif lewat **RMSE, MAE, dan sMAPE**. Di kanan, **deteksi anomali**
> memakai Isolation Forest atas dua fitur: volume harian dan z-score robust
> (median 7 hari sebelumnya, diskalakan MAD). Hari yang ditandai merah adalah lonjakan
> atau penurunan tidak wajar — misalnya peristiwa besar yang tiba-tiba ramai diberitakan.
> Metrik **Precision, Recall, dan F1** ditampilkan apa adanya sebagai evaluasi
> terhadap label pembanding berbasis z-score, bukan klaim akurasi mutlak."

**Gerakan mouse:**
1. Klik tab **"🤖 Analitik Lanjutan"**.
2. Sorot angka metrik peramalan (RMSE / MAE / sMAPE).
3. Turunkan kursor ke grafik anomali, tunjuk titik merah.
4. Buka expander tabel anomali, sebut 1–2 tanggal teratas.

---

### Segmen 7 — Tab 5: Tabel Data & Unduh CSV (± 25 detik)

**Narasi:**
> "Tab terakhir, **Tabel Data**, menampilkan **1.000 artikel dengan teks terpanjang**
> dari kombinasi filter aktif. Pengguna bisa mengunduh hasilnya sebagai **CSV**
> untuk analisis lanjutan — cukup klik tombol **Unduh sebagai CSV**."

**Gerakan mouse:**
1. Klik tab **"📋 Tabel Data"**.
2. Gulir sedikit ke bawah untuk memperlihatkan isi tabel (judul, portal, tanggal).
3. Tunjukkan tombol **"⬇️ Unduh sebagai CSV"** (jangan diklik — cukup tunjuk).

---

### Segmen 8 — Demo Filter Interaktif (± 35 detik)

**Narasi:**
> "Sebagai demo interaktivitas, saya akan memfilter data. Saya pilih **Jenis Isu:
> **Bencana**, lalu klik **Terapkan Filter**. Seluruh KPI dan tab — termasuk peramalan
> dan deteksi anomali — akan diperbarui
> otomatis — hanya artikel terkait bencana yang tersisa. Ini menunjukkan dashboard
> benar-benar responsif terhadap filter."

**Gerakan mouse:**
1. Gulir ke **sidebar**.
2. Di **"Jenis Isu"**, klik dropdown → centang **Bencana**.
3. Klik tombol **"Terapkan Filter"**.
4. **Tunggu 10–30 detik** hingga spinner hilang dan KPI atas berubah. Selama
   menunggu, katakan: *"Proses agregasi dijalankan langsung di DuckDB dan hasilnya
   di-cache oleh Streamlit, jadi penyaringan berikutnya lebih cepat."*
5. Jika sempat, klik tab **"📈 Tren Temporal"** untuk menunjukkan grafik kini hanya
   data Bencana.

**Alternatif tanpa menunggu lama:** gunakan filter **Portal** (pilih 1 portal, mis.
`detik.com`) — filter ini lebih cepat karena menyaring baris di awal pipeline.

---

### Segmen 9 — Temuan Utama & Penutup (± 35 detik)

> ⚠️ **PENTING:** Angka di bawah (622 ribu artikel, 4.959 portal, 47%, 56 ribu bencana, F1 anomali 1,00)
> adalah hasil eksplorasi lama. **Baca ulang angka langsung dari 4 KPI di atas dashboard**
> sebelum presentasi, lalu sebutkan angka yang tampil saat itu. Jangan hafalkan angka basi.

**Narasi:**
> "Ringkasan temuan utama dari dashboard ini, dengan rentang default 2025–2026:
> terdapat **622 ribu artikel valid**, dari **4.959 portal aktif**, mencakup
> **1.003 wilayah**. Distribusi isu didominasi kategori Lainnya, disusul Politik
> dan Ekonomi-APBD — namun **Bencana** tetap menjadi isu besar dengan **56 ribu**
> artikel. Dari sisi portal, dua portal teratas saja menutup **47%** artikel nasional.
> Kode sumber tersedia di **GitHub [@malthoft](https://github.com/malthoft)**,
> dashboard berjalan live di **Streamlit Community Cloud**. Terima kasih — wassalamualaikum."

**Gerakan mouse:**
1. Klik tab pertama kembali, atau kembali ke tampilan KPI atas.
2. Tunjuk angka KPI sambil menyebutkannya.
3. Akhiri dengan kursor di **judul dashboard**.

---

## ✅ Checklist Rekam (centang saat praktik)

- [ ] Space status **Running**, data sudah termuat, KPI atas tampil angka
- [ ] Filter sidebar di kondisi default
- [ ] Browser layar penuh (`F11`), tanpa notifikasi popup
- [ ] Mikrofon jernih, ruangan sepi
- [ ] Praktik narasi 1× penuh sebelum rekam (hitung durasi tiap segmen)
- [ ] Alat rekam siap (OBS/Game Bar)
- [ ] Sediakan air minum di samping
- [ ] Setelah rekam: dengarkan ulang, cek audio & tidak ada popup

---

## 💡 Tips Rekam Sukses

1. **Latihan 1× penuh** tanpa merekam dulu — hitung durasi tiap segmen dengan timer.
2. **Jangan buru-buru** menunggu spinner hilang; lanjutkan narasi agar tidak ada keheningan.
3. **Filter Bencana** bisa lambat (10–30 detik). Jika takut kaku, gunakan filter
   **Portal** (lebih cepat) sebagai demo interaktivitas.
4. **Popup muncul tiba-tiba?** Jangan panik — tutup dan lanjutkan, atau ulangi segmen
   itu saja (rekam per segmen lalu gabung di editor).
5. **Format ekspor** OBS: MP4 (H.264), 1080p, 30fps, audio 128kbps.
6. **Batas durasi** 3–5 menit. Jika lewat, pangkas bagian demo filter atau perpanjang
   narasi Temuan Utama.

---

## 📂 Struktur Presentasi Ini

```text
D:\Semester 7\Big Data\tugas2\
├── PRESENTASI.md                    ← file ini (skrip + panduan rekam)
├── README.md                        ← tautan live + repo + video demo
├── PANDUAN_DEPLOY.md                ← cara deploy ke HF Spaces
└── docs\
    └── architecture.md              ← arsitektur produk data
```

Setelah rekam, unggah video ke YouTube (set **Unlisted**) lalu tempel tautannya ke
README section **Tautan Produk Data → Video Demo (3–5 Menit)**.
