# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

## Informasi Dataset Kelompok

- **Nama Dataset:** **USGS Global Earthquake Catalog**
- **Sumber Data:** [huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog](https://huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog)
- **Ukuran File Mentah:** 527 MB
- **Jumlah Baris:** 2864890
- **Format File:** CSV

---

## Instruksi Pengunduhan & Penyiapan Data

Tuliskan perintah atau script untuk mengunduh dataset secara otomatis:

```Shell
git clone https://huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog
```

---

## Skema Struktur Kolom Data

| Nama Kolom       | Tipe Data | Deskripsi Makna Bisnis         |
| ---------------- | :-------: | ------------------------------ |
| `timestamp`    | Datetime | Waktu terjadinya gempa         |
| `wilayah`      |   Utf8   | Nama provinsi / kota / stasiun |
| `kategori`     |   Utf8   | Pengelompokan jenis data       |
| `nilai_metrik` |  Float64  | Angka pengukuran<br /> utama   |
