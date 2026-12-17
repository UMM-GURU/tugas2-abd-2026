# 🎬 Skrip Presentasi & Demo — 5 Menit

> Panduan **demo 5 menit** dashboard live Streamlit Community Cloud.
> Dipakai untuk presentasi langsung ATAU rekaman video (OBS Studio / Xbox Game Bar).

---

## 📋 Informasi Rekam

| Parameter | Nilai |
|-----------|-------|
| **Durasi target** | 5 menit (4:50–5:00) |
| **URL live** | `https://tugas2-abd-2026-cubkwpwdw9exbxklfrizu3.streamlit.app/` |
| **Repo** | `https://github.com/malthoft/tugas2-abd-2026` |
| **Narasi** | Indonesia, santai tapi jelas |
| **Total segmen** | 9 segmen (intro → 5 tab → demo filter → penutup) |

### Anggaran Waktu

| # | Segmen | Durasi | Kumulatif |
|---|--------|:------:|:---------:|
| 1 | Pembukaan | 0:25 | 0:25 |
| 2 | Problem & Solusi | 0:30 | 0:55 |
| 3 | Tab 1 — Tren Temporal | 0:40 | 1:35 |
| 4 | Tab 2 — Distribusi & Komposisi | 0:40 | 2:15 |
| 5 | Tab 3 — Peta Wilayah | 0:25 | 2:40 |
| 6 | Tab 4 — Tabel Data | 0:20 | 3:00 |
| 7 | Tab 5 — Analitik Lanjutan | 0:50 | 3:50 |
| 8 | Demo Filter Interaktif | 0:35 | 4:25 |
| 9 | Insight & Penutup | 0:35 | 5:00 |

---

## 🛠️ Persiapan Sebelum Merekam

### Langkah 1 — Buka dashboard, tunggu data termuat

1. Buka URL live di atas.
2. Buka **±10 menit sebelum** rekam. Pemuatan pertama mengunduh 542 MB dari Hugging Face
   Datasets dan bisa butuh beberapa menit — lakukan sebelum rekam agar tidak tampil loading.
3. Pastikan 4 KPI atas sudah muncul angkanya (bukan `—`).

### Langkah 2 — Filter default

Filter sidebar adalah **form**: perubahan baru berlaku setelah tombol **Terapkan Filter** diklik.
Pastikan kondisi default:

- **Wilayah Kab/Kota:** kosong (= semua)
- **Jenis Isu:** semua terpilih (= semua)
- **Portal Berita:** semua terpilih (= semua)
- **Rentang Tanggal:** `2025-01-01` s/d tanggal maksimum tersedia
- **Granularitas Tren:** `harian`

### Langkah 3 — Layar & audio

- Browser layar penuh (`F11`), zoom `Ctrl + Minus` 1–2× bila perlu.
- Headset bermikrofon, ruangan sepi, Windows Focus Assist aktif.

### Langkah 4 — Alat rekam

| Alat | Cara | Catatan |
|------|------|---------|
| **OBS Studio** (disarankan) | Display Capture → **Start Recording** | Kualitas terbaik, bisa pilih area |
| **Xbox Game Bar** | `Win + G` → ikon rekam | Bawaan Windows, tanpa install |
| **PowerPoint** | Insert → Screen Recording | Langsung jadi slide |

---

## 🎙️ Skrip Narasi & Gerakan Mouse

### Segmen 1 — Pembukaan (0:00–0:25)

> "Assalamualaikum, nama saya **Muhammad Althof Taqiyyuddin**, NIM **202310370311023**.
> Ini produk data individu saya untuk **Tugas 2** mata kuliah **Analisis Big Data**:
> **Dashboard Analitik Isu Nasional Indonesia** — menjelajah lebih dari **640 ribu artikel**
> dari **ribuan portal** berita Indonesia, sudah live lewat **Streamlit Community Cloud**."

**Mouse:** kursor di **judul dashboard**. Jangan klik.

---

### Segmen 2 — Problem & Solusi (0:25–0:55)

> "Berita Indonesia tersebar di ribuan portal. Tanpa alat bantu, sulit melacak **isu apa yang
> paling banyak dibahas**, **portal mana yang paling aktif**, dan **isu apa yang sedang menguat**.
> Dashboard ini merangkum 640 ribu artikel ke dalam **5 tab** — Tren Temporal, Distribusi,
> Peta Wilayah, Tabel Data, Analitik Lanjutan — dengan filter di sidebar. Dibangun dengan
> **Streamlit** di atas **DuckDB** yang membaca Parquet langsung lewat `hf://`, tanpa server database."

**Mouse:** dari **4 KPI atas** turun ke **sidebar kiri**. Tunjuk, jangan klik.

---

### Segmen 3 — Tab 1: Tren Temporal (0:55–1:35)

> "Tab pertama, **Tren Temporal**, volume pemberitaan per periode. Garis biru muda adalah
> jumlah artikel, garis biru tebal adalah **rata-rata bergerak 7 hari** — memisahkan lonjakan
> nyata dari kebisingan harian. Di bawah ada **range slider** untuk memperbesar periode."

**Mouse:**
1. Klik tab **"📈 Tren Temporal"**.
2. Tunggu garis + MA-7 muncul.
3. Tahan kursor di satu puncak: *"Di sini ada lonjakan yang cukup signifikan."*
4. Arahkan ke **range slider** di bawah grafik — sebut fungsinya, jangan seret.

> Granularitas tetap `harian` di segmen ini; perubahan dipakai di Segmen 8.

---

### Segmen 4 — Tab 2: Distribusi & Komposisi (1:35–2:15)

> "Tab kedua: isu apa yang paling banyak diberitakan, dan portal mana yang dominan?
> Grafik batang menampilkan **6 kategori isu** hasil pencocokan kata kunci judul — Bencana,
> Politik, Kriminal, Ekonomi-APBD, Olahraga, Sosial-Budaya, dan Lainnya. Pie chart menunjukkan
> proporsinya. Di bawah, **kurva Pareto 20 portal teratas** — dua portal teratas saja sudah
> menutup hampir separuh artikel nasional."

**Mouse:**
1. Klik tab **"📊 Distribusi & Komposisi"**.
2. Tunjuk bar tertinggi: *"Lainnya mendominasi, disusul Politik dan Ekonomi-APBD."*
3. Ke **pie chart**, lalu ke **kurva Pareto**.
4. Tunjuk bar teratas + garis kumulatif.

---

### Segmen 5 — Tab 3: Peta Wilayah (2:15–2:40)

> "Tab ketiga, **Peta Wilayah**, menampilkan **20 kabupaten/kota** dengan pemberitaan terbanyak.
> **Kota Malang, Kota Medan, dan Kota Semarang** di posisi teratas, masing-masing sekitar
> **5 ribu artikel** dalam rentang default."

**Mouse:** klik **"🗺️ Peta Wilayah"** → tunggu bar → kursor dari bar teratas ke bawah sambil
menyebut 3 kota teratas.

---

### Segmen 6 — Tab 4: Tabel Data (2:40–3:00)

> "Tab keempat, **Tabel Data**, menampilkan **1.000 artikel dengan teks terpanjang** dari
> kombinasi filter aktif. Hasilnya bisa diunduh sebagai **CSV** untuk analisis lanjutan."

**Mouse:** klik **"📋 Tabel Data"** → gulir sedikit agar judul/portal/tanggal terlihat →
tunjuk tombol **"⬇️ Unduh Ringkasan CSV"** (jangan diklik).

---

### Segmen 7 — Tab 5: Analitik Lanjutan (3:00–3:50)

> "Tab kelima, analitik lanjutan. Di atas, model regresi fitur lag — lag-1, lag-7, dan
> rata-rata 7 hari — **memperkirakan volume pemberitaan 7 hari ke depan**, split kronologis
> 80% latih / 20% uji, dievaluasi dengan **RMSE, MAE, dan sMAPE** apa adanya. Di bawah,
> **deteksi anomali** memakai **Isolation Forest** atas volume harian dan z-score robust;
> hari bertanda merah adalah lonjakan atau penurunan tidak wajar. **Precision, Recall, F1**
> diukur terhadap label pembanding z-score |z| ≥ 3 — bukan klaim akurasi mutlak."

**Mouse:**
1. Klik tab **"🤖 Analitik Lanjutan"**.
2. Tunggu spinner "Melatih model & deteksi anomali..." hilang.
3. Sorot metrik peramalan (RMSE / MAE / sMAPE).
4. Ke grafik **Aktual vs Prediksi**.
5. Turun ke grafik anomali, tunjuk titik merah (×).
6. Buka expander tabel anomali, sebut 1–2 tanggal teratas.

> **Wajib:** buka tab ini **sekali sebelum rekam** agar model ter-cache, lalu kembali ke tab 1.

---

### Segmen 8 — Demo Filter Interaktif (3:50–4:25)

> "Sebagai demo interaktivitas, saya ubah granularitas tren dari **harian** ke **bulanan**,
> lalu klik **Terapkan Filter**. KPI dan seluruh tab diperbarui — judul grafik ikut berubah
> jadi tren bulanan. Agregasi dijalankan di DuckDB lalu di-cache Streamlit, jadi filter
> berikutnya lebih cepat."

**Mouse:**
1. Gulir ke **sidebar**.
2. **Granularitas Tren** → pilih `bulanan`.
3. Klik **"Terapkan Filter"**.
4. Tunggu spinner hilang, sebut: *"Judul grafik sekarang tren bulanan."*
5. Klik tab **"📈 Tren Temporal"** untuk memperlihatkan perubahan.

**Alternatif lebih cepat:** filter **Portal Berita** → pilih 1 portal → Terapkan Filter
(menyaring baris di awal pipeline). Lebih lambat: filter Jenis Isu (10–30 detik).

---

### Segmen 9 — Insight & Penutup (4:25–5:00)

> ⚠️ **Baca angka langsung dari 4 KPI di atas dashboard** sebelum presentasi. Angka di bawah
> hasil eksplorasi default; verifikasi ulang di layar, jangan hafalkan.

> "Ringkasan temuan, rentang 2025–2026: sekitar **622 ribu artikel valid**, dari
> **4.959 portal aktif**, mencakup **1.003 wilayah**. Distribusi isu didominasi kategori
> Lainnya, disusul Politik dan Ekonomi-APBD, sementara **Bencana** tetap isu besar dengan
> **56 ribu** artikel. Dari sisi portal, dua portal teratas menutup **47%** artikel nasional.
> Kode sumber di **GitHub @malthoft**, dashboard live di **Streamlit Community Cloud**.
> Terima kasih — wassalamualaikum."

**Mouse:** kembali ke tampilan KPI atas, tunjuk tiap angka sambil menyebutnya, akhiri kursor
di **judul dashboard**.

---

## ✅ Checklist Rekam

- [ ] Status **Running**, data termuat, 4 KPI tampil angka
- [ ] Filter sidebar default (semua isu & portal, `harian`)
- [ ] Tab 5 sudah dibuka sekali sebelum rekam (model ter-cache)
- [ ] Browser layar penuh (`F11`), notifikasi mati
- [ ] Mikrofon jernih, ruangan sepi
- [ ] Latihan 1× penuh dengan timer — tiap segmen tidak lewat batas
- [ ] Alat rekam siap
- [ ] Setelah rekam: dengarkan ulang, cek audio & tidak ada popup

---

## 💡 Tips

1. **Latihan 1× penuh** tanpa merekam, hitung durasi tiap segmen dengan timer.
2. **Jangan diam menunggu spinner** — isi dengan narasi teknis (DuckDB, cache Streamlit).
3. **Segmen 7 paling berisiko lambat**: buka tab sekali sebelum rekam.
4. **Popup muncul?** Tutup, lanjutkan, atau rekam ulang segmen itu lalu gabung di editor.
5. **Ekspor OBS:** MP4 (H.264), 1080p, 30fps, audio 128kbps.
6. **Batas 5 menit.** Kalau lewat: pangkas Segmen 6 (tabel) dan Segmen 8 (filter).

---

## 📂 Struktur Terkait

```text
D:\Semester 7\Big Data\tugas2\
├── PRESENTASI.md        ← file ini (skrip + panduan rekam)
├── README.md            ← tautan live + repo + video demo
├── PANDUAN_DEPLOY.md    ← langkah deploy Streamlit Community Cloud
└── docs\
    └── architecture.md  ← arsitektur produk data
```

Setelah rekam, unggah ke YouTube (**Unlisted**) lalu tempel tautannya ke README bagian
**Tautan Produk Data → Video Demo (3–5 Menit)**.
