# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

| Parameter | Keterangan |
|---|---|
| Nama Dataset | USGS Global Earthquake Catalog |
| Sumber Data | [Hugging Face Dataset](https://huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog) |
| Format Data | CSV |
| Jumlah File CSV | 272 |
| Ukuran Dataset Mentah | 529,24 MB |
| Jumlah Baris Mentah | 2.864.896 |
| Jumlah Baris Kosong | 6 |
| Jumlah Baris Nonkosong | 2.864.890 |
| Jumlah Kolom | 22 |
| Duplikasi ID Tidak Kosong | 0 |
| File dengan Header Berbeda | 0 |

### Dataset Validation

Validasi dataset dilakukan menggunakan Polars Lazy API
melalui notebook berikut:

[`notebooks/01_data_validation.ipynb`](../notebooks/01_data_validation.ipynb)

Pemeriksaan dilakukan terhadap struktur file, jumlah
record, konsistensi header, missing values, duplikasi ID,
baris kosong, tipe data, rentang waktu, kelengkapan periode,
koordinat geografis, magnitudo, kedalaman, dan kategori
kejadian seismik.

Rentang waktu kejadian yang tervalidasi adalah 1 Januari 2001
hingga 25 Oktober 2025. Terdapat 26 bulan tanpa file CSV maupun
record; 35.839 nilai magnitudo kosong, 109.661 nilai kedalaman
negatif, dan 9 nilai kedalaman di atas 700 km. Tidak ditemukan
ID duplikat, perbedaan header, atau koordinat tidak valid.

Dataset mentah tetap dipertahankan tanpa perubahan.
Proses data cleaning dan feature engineering akan
dilakukan pada tahapan berikutnya.

---

## Instruksi Pengunduhan & Penyiapan Data

Tuliskan perintah atau script untuk mengunduh dataset secara otomatis:

```Shell
git clone https://huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog
```

---

## Skema Struktur Kolom Data

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `time` | Datetime | Waktu terjadinya gempa bumi (UTC) |
| `latitude` | Float64 | Koordinat lintang lokasi gempa |
| `longitude` | Float64 | Koordinat bujur lokasi gempa |
| `depth` | Float64 | Kedalaman pusat gempa (km) |
| `mag` | Float64 | Besarnya magnitudo gempa |
| `magType` | Utf8 | Jenis pengukuran magnitudo |
| `nst` | Float64 | Jumlah stasiun seismik untuk menentukan lokasi gempa |
| `gap` | Float64 | Celah azimut terbesar antarstasiun seismik (derajat) |
| `dmin` | Float64 | Jarak episentrum ke stasiun terdekat (derajat) |
| `rms` | Float64 | RMS residual waktu tempuh gelombang seismik (detik) |
| `net` | Utf8 | Kode jaringan seismik penyedia informasi |
| `id` | Utf8 | Identitas unik kejadian seismik |
| `updated` | Datetime | Waktu terakhir pembaruan data (UTC) |
| `place` | Utf8 | Deskripsi lokasi geografis gempa |
| `type` | Utf8 | Kategori kejadian seismik |
| `horizontalError` | Float64 | Ketidakpastian posisi horizontal (km) |
| `depthError` | Float64 | Ketidakpastian kedalaman gempa (km) |
| `magError` | Float64 | Ketidakpastian pengukuran magnitudo |
| `magNst` | Float64 | Jumlah stasiun untuk menghitung magnitudo |
| `status` | Utf8 | Status peninjauan data kejadian |
| `locationSource` | Utf8 | Sumber penentuan lokasi gempa |
| `magSource` | Utf8 | Sumber penentuan magnitudo gempa |
