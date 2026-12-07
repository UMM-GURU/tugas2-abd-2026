# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam pengembangan dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** Pavana — Data Cuaca dan Titik Panas Kalimantan
- **Sumber Data:** [Hugging Face — myudak/pavana](https://huggingface.co/datasets/myudak/pavana)
- **Dataset yang Digunakan:** `hotspot_kalimantan.parquet`
- **Ukuran File:** ±26,73 MB
- **Jumlah Baris:** 1.156.755 baris
- **Jumlah Kolom:** 21 kolom
- **Format File:** Parquet
- **Rentang Data:** 1 Januari 2024 – 14 Oktober 2026
- **Wilayah Observasi:** Kalimantan, Indonesia

Dataset ini digunakan untuk membangun dashboard pemantauan lingkungan yang berfokus pada analisis persebaran titik panas (*hotspot*), tren waktu deteksi, tingkat kepercayaan deteksi, dan intensitas energi panas.

---

## Instruksi Pengunduhan & Penyiapan Data

Dataset dapat diunduh secara langsung dari Hugging Face menggunakan perintah berikut:

```bash
mkdir -p data

curl -L "https://huggingface.co/datasets/myudak/pavana/resolve/main/processed/hotspot_kalimantan.parquet" -o "data/hotspot_kalimantan.parquet"
```

Alternatif pengunduhan menggunakan Hugging Face CLI:

```bash
hf download myudak/pavana processed/hotspot_kalimantan.parquet --repo-type dataset --local-dir data
```

Setelah proses pengunduhan selesai, pastikan file `hotspot_kalimantan.parquet` tersedia di dalam folder `data/`.

Struktur folder:

```text
data/
├── README.md
└── hotspot_kalimantan.parquet
```

---

## Skema Struktur Kolom Data

Dataset hotspot memiliki 21 kolom. Berikut merupakan kolom-kolom utama yang digunakan dalam analisis dashboard.

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|---|:---:|---|
| `lat` | Float | Koordinat lintang lokasi hotspot |
| `lon` | Float | Koordinat bujur lokasi hotspot |
| `brightness` | Float | Tingkat kecerahan yang terdeteksi oleh sensor satelit |
| `acq_date` | Date | Tanggal terdeteksinya hotspot |
| `acq_time` | Integer | Waktu akuisisi data hotspot |
| `acquired_at` | Datetime | Waktu lengkap pencatatan deteksi hotspot |
| `satellite` | Utf8 | Identitas satelit yang melakukan deteksi |
| `instrument` | Utf8 | Instrumen atau sensor pengamatan |
| `frp_mw` | Float | *Fire Radiative Power*, indikator energi radiasi dari sumber panas |
| `confidence_pct` | Float | Tingkat kepercayaan deteksi hotspot dalam persentase |
| `confidence_class` | Utf8 | Kategori tingkat kepercayaan deteksi |
| `source_sensor` | Utf8 | Sumber sensor yang menghasilkan data |
| `daynight` | Utf8 | Keterangan deteksi pada siang atau malam hari |
| `type` | Integer | Kode jenis deteksi berdasarkan sumber data |

**Catatan:** Tabel ini memuat kolom-kolom utama yang direncanakan untuk analisis. Nama dan tipe data seluruh kolom perlu diverifikasi kembali menggunakan skema asli file Parquet sebelum implementasi query final.