# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

> **Data teks:** boleh jika setiap baris memiliki kolom waktu dan kategori/wilayah. Hasil NLP disimpan sebagai kolom baru dalam Parquet (lihat README utama, bagian Jenis Data).

## Informasi Dataset Kelompok

- **Nama Dataset:** Data Cuaca Per Jam 38 Ibu Kota Provinsi Indonesia 2021–2025 (Open-Meteo Historical Weather API, reanalisis ERA5)
- **Sumber Data:** https://open-meteo.com/en/docs/historical-weather-api
- **Ukuran File Mentah:** 25,7 MB (Parquet, kompresi zstd)
- **Jumlah Baris:** 1.665.312 baris (38 kota × 43.824 jam)
- **Format File:** Parquet

**Cakupan data:**
- **Wilayah:** 38 ibu kota provinsi, dari Banda Aceh sampai Merauke
- **Periode:** 1 Januari 2021 – 31 Desember 2025
- **Frekuensi:** per jam
- **Variabel:** suhu, suhu terasa, kelembapan, curah hujan, tutupan awan, tekanan udara, kecepatan dan hembusan angin, serta kode cuaca WMO

**Lisensi:** Data cuaca dari [Open-Meteo.com](https://open-meteo.com/), lisensi CC BY 4.0. Penggunaan API gratis hanya untuk keperluan non-komersial (termasuk pendidikan).

---

## Instruksi Pengunduhan & Penyiapan Data

### Otomatis saat dashboard dijalankan (tidak perlu langkah apa pun)

Jika file `data/cuaca_indonesia.parquet` belum ada, `src/queries.py` (fungsi `get_koneksi()`) otomatis
mengunduhnya sekali dari HuggingFace Datasets lewat `src/utils.py` (fungsi `unduh_dataset()`).
Cara ini dipakai di **Streamlit Community Cloud**, yang tidak menjalankan Dockerfile.

- File diunduh dulu ke nama sementara, lalu dicek bahwa isinya benar-benar file Parquet sebelum dipakai,
  sehingga unduhan yang terputus tidak meninggalkan file rusak.
- Lokasi file dan alamat unduhan bisa diganti lewat environment variable:

| Variabel | Bawaan | Kegunaan |
|----------|--------|----------|
| `CUACA_PARQUET` | `data/cuaca_indonesia.parquet` | Lokasi file dataset |
| `CUACA_URL` | URL HuggingFace di bawah | Sumber unduhan jika file belum ada |

### Opsi A — Unduh manual file Parquet yang sudah jadi

Dataset hasil olahan disimpan di HuggingFace Datasets:
[`nurul2604/cuaca-indonesia`](https://huggingface.co/datasets/nurul2604/cuaca-indonesia).

Linux / macOS / Git Bash:

```bash
mkdir -p data
curl -L -o data/cuaca_indonesia.parquet \
  https://huggingface.co/datasets/nurul2604/cuaca-indonesia/resolve/main/cuaca_indonesia.parquet
```

Windows PowerShell:

```powershell
$ProgressPreference = 'SilentlyContinue'
Invoke-WebRequest -Uri "https://huggingface.co/datasets/nurul2604/cuaca-indonesia/resolve/main/cuaca_indonesia.parquet" -OutFile "data\cuaca_indonesia.parquet"
```

### Opsi B — Bangun ulang dari API Open-Meteo

```bash
pip install -r requirements.txt
python src/extract.py
```

Skrip ini:
1. Mengambil data setiap kota per tahun dari API dan menyimpannya sebagai cache di `data/raw/`.
2. Menggabungkan semua file, mengganti nama kolom ke bahasa Indonesia, menambahkan waktu lokal (WIB/WITA/WIT), kolom tahun/bulan/jam, dan kategori cuaca.
3. Menghapus baris kosong dan duplikat, lalu menyimpan hasilnya ke `data/cuaca_indonesia.parquet`.

Prosesnya memakan waktu sekitar 1,5 jam karena ada jeda antar permintaan untuk mematuhi batas API gratis (5.000 panggilan/jam). Kalau terhenti, jalankan ulang perintah yang sama; file yang sudah terunduh akan dilewati.

---

## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `waktu_utc` | Datetime | Waktu observasi dalam UTC |
| `waktu_lokal` | Datetime | Waktu observasi dalam zona waktu setempat (WIB/WITA/WIT) |
| `tahun` | Int16 | Tahun (waktu lokal), untuk filter dan agregasi |
| `bulan` | Int8 | Bulan 1–12 (waktu lokal), untuk analisis musiman |
| `jam` | Int8 | Jam 0–23 (waktu lokal), untuk pola harian |
| `kode_provinsi` | Utf8 | Kode singkat provinsi, misalnya `DKI` atau `JATIM` |
| `provinsi` | Utf8 | Nama provinsi |
| `kota` | Utf8 | Nama ibu kota provinsi (titik pengamatan) |
| `wilayah` | Utf8 | Kelompok pulau: Sumatera, Jawa, Bali & Nusa Tenggara, Kalimantan, Sulawesi, Maluku, Papua |
| `zona_waktu` | Utf8 | WIB, WITA, atau WIT |
| `lat` | Float64 | Lintang titik pengamatan, untuk peta |
| `lon` | Float64 | Bujur titik pengamatan, untuk peta |
| `suhu_c` | Float64 | Suhu udara 2 m di atas tanah (°C) |
| `suhu_terasa_c` | Float64 | Suhu yang dirasakan tubuh (°C) |
| `kelembapan_pct` | Int16 | Kelembapan relatif (%) |
| `curah_hujan_mm` | Float64 | Total curah hujan dalam satu jam (mm) |
| `tutupan_awan_pct` | Int16 | Persentase langit tertutup awan (%) |
| `tekanan_hpa` | Float64 | Tekanan udara permukaan (hPa) |
| `kecepatan_angin_kmh` | Float64 | Kecepatan angin 10 m (km/jam) |
| `hembusan_angin_kmh` | Float64 | Hembusan angin maksimum 10 m (km/jam) |
| `kode_cuaca` | Int16 | Kode kondisi cuaca standar WMO |
| `kategori_cuaca` | Utf8 | Kategori cuaca: Cerah, Berawan, Berkabut, Gerimis, Hujan Ringan/Sedang/Lebat, Badai Petir |

**Catatan:** Data berasal dari model reanalisis ERA5 (resolusi grid sekitar 25 km), bukan pengukuran langsung stasiun BMKG. Nilainya mewakili kondisi rata-rata di sekitar titik koordinat kota.

---

## Catatan Kualitas Data

Hasil pemeriksaan saat membangun query engine:

- **Kategori cuaca yang benar-benar muncul ada 6:** Cerah, Berawan, Gerimis, Hujan Ringan, Hujan Sedang,
  Hujan Lebat. Kategori *Berkabut* dan *Badai Petir* tidak pernah muncul, sehingga pilihan filter di dashboard
  diambil dari data (`daftar_kategori()`), bukan dari daftar tetap.
- **Ada 294 baris bertahun 2026.** Data diambil per jam dalam UTC sampai 31 Desember 2025 pukul 23.00 UTC,
  yang di WIB/WITA/WIT sudah masuk 1 Januari 2026 (38 kota × 7–9 jam). Sebaliknya, 2021 waktu lokal baru
  dimulai pukul 07.00 WIB / 08.00 WITA / 09.00 WIT. Dashboard membatasi data ke `tahun` 2021–2025
  (view `cuaca` di `src/queries.py`), sehingga yang dianalisis **1.665.018 baris**.
- Sebaran baris per tahun ada di [`docs/benchmark_partisi.md`](../docs/benchmark_partisi.md).

---

## Pengujian dan Dokumentasi Terkait

| Dokumen | Isi |
|---------|-----|
| [`docs/queries.md`](../docs/queries.md) | Daftar fungsi kueri (nama, input, output) untuk `app.py` |
| [`docs/benchmark_partisi.md`](../docs/benchmark_partisi.md) | Perbandingan file tunggal vs partisi per tahun |
| [`docs/benchmark_caching.md`](../docs/benchmark_caching.md) | Waktu kueri tanpa cache vs dengan `@st.cache_data` |
| [`tests/`](../tests/) | Tes `pytest` untuk `src/queries.py` dan `src/utils.py` |

Tes memakai dataset tiruan kecil dengan skema yang sama (dibuat otomatis di `tests/conftest.py`),
sehingga bisa berjalan di GitHub Actions tanpa file Parquet asli:

```bash
python -m pytest -q
```