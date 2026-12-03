# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** 311-data/2024
- **Sumber Data:** https://huggingface.co/datasets/311-data/2024
- **Jenis Dataset:** Tabular Text
- **Tahun Data:** 2024
- **Ukuran File Mentah:** 142 MB
- **Jumlah Baris:** 1.442.297
- **Format File:** Parquet
- **Lisensi:** GNU General Public License v3.0 (GPL-3.0)

---

## Instruksi Pengunduhan & Penyiapan Data

Tuliskan perintah atau script untuk mengunduh dataset secara otomatis:

```bash
import os
import requests

os.makedirs("data/raw", exist_ok=True)

url = "https://huggingface.co/datasets/311-data/2024/resolve/main/2024.parquet"

response = requests.get(url, stream=True)
response.raise_for_status()

with open("data/raw/2024.parquet", "wb") as file:
    for chunk in response.iter_content(chunk_size=1024 * 1024):
        if chunk:
            file.write(chunk)

print("Dataset berhasil diunduh!")
```

---

## Skema Struktur Kolom Data

| Nama Kolom                  | Tipe Data | Deskripsi Makna Bisnis                                             |
| --------------------------- | --------- | ------------------------------------------------------------------ |
| `SRNumber`                  | String    | Nomor identifikasi unik laporan atau permintaan layanan masyarakat |
| `CreatedDate`               | Timestamp | Tanggal dan waktu laporan dibuat                                   |
| `UpdatedDate`               | Timestamp | Tanggal dan waktu terakhir laporan diperbarui                      |
| `ActionTaken`               | String    | Tindakan yang dilakukan untuk menangani laporan                    |
| `Owner`                     | String    | Departemen atau instansi yang bertanggung jawab atas laporan       |
| `RequestType`               | String    | Jenis atau kategori permintaan layanan masyarakat                  |
| `Status`                    | String    | Status penanganan atau penyelesaian laporan                        |
| `RequestSource`             | String    | Sumber masuknya laporan masyarakat                                 |
| `CreatedByUserOrganization` | String    | Organisasi yang membuat atau mengirimkan laporan                   |
| `MobileOS`                  | String    | Sistem operasi perangkat yang digunakan untuk membuat laporan      |
| `Anonymous`                 | String    | Informasi apakah laporan dibuat secara anonim                      |
| `AssignTo`                  | String    | Unit atau petugas yang ditugaskan menangani laporan                |
| `ServiceDate`               | Timestamp | Tanggal pelaksanaan layanan atau penanganan laporan                |
| `ClosedDate`                | Timestamp | Tanggal dan waktu laporan dinyatakan selesai atau ditutup          |
| `AddressVerified`           | String    | Informasi status verifikasi alamat lokasi laporan                  |
| `ApproximateAddress`        | String    | Informasi apakah alamat lokasi laporan merupakan perkiraan         |
| `Address`                   | String    | Alamat lokasi terjadinya permasalahan                              |
| `HouseNumber`               | Int64     | Nomor bangunan pada lokasi laporan                                 |
| `Direction`                 | String    | Informasi arah jalan pada lokasi laporan                           |
| `StreetName`                | String    | Nama jalan tempat permasalahan dilaporkan                          |
| `Suffix`                    | String    | Jenis atau akhiran nama jalan                                      |
| `ZipCode`                   | Int64     | Kode pos wilayah lokasi laporan                                    |
| `Latitude`                  | Float64   | Koordinat garis lintang lokasi laporan                             |
| `Longitude`                 | Float64   | Koordinat garis bujur lokasi laporan                               |
| `Location`                  | String    | Informasi geografis atau geometri lokasi laporan                   |
| `TBMPage`                   | Int64     | Nomor halaman referensi peta Thomas Brothers Map                   |
| `TBMColumn`                 | String    | Kolom referensi lokasi pada Thomas Brothers Map                    |
| `TBMRow`                    | Int64     | Baris referensi lokasi pada Thomas Brothers Map                    |
| `APC`                       | String    | Wilayah Area Planning Commission tempat laporan berada             |
| `CD`                        | Int64     | Nomor distrik dewan kota tempat laporan berada                     |
| `CDMember`                  | String    | Nama anggota dewan kota yang mewakili wilayah laporan              |
| `NC`                        | Int64     | Nomor wilayah Neighborhood Council                                 |
| `NCName`                    | String    | Nama wilayah Neighborhood Council                                  |
| `PolicePrecinct`            | String    | Wilayah yurisdiksi kepolisian yang mencakup lokasi laporan         |