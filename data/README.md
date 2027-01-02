# Data perjalanan taksi kuning

Sumber otoritatif adalah [NYC Taxi & Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Tim memakai [tiga partisi dari salinan publik dknoxon di Hugging Face](https://huggingface.co/datasets/dknoxon/nyc-tlc-yellow-2024-25/tree/952bf70ac969c75e7d4682fe778ef0231764b9ae/year%3D2024), berlisensi CC BY 4.0 menurut kartu dataset. [Kamus zona](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv) disediakan TLC. Lintas Kota mengubah data sumber menjadi agregat per jam. Tim tidak mengunggah ulang catatan perjalanan individu.

| Partisi 2024 | Byte mentah | Baris masukan | Duplikat persis | Lolos |
|---|---:|---:|---:|---:|
| Januari | 49.961.641 | 2.964.624 | 0 | 2.851.166 |
| Februari | 50.349.284 | 3.007.526 | 1 | 2.886.627 |
| Maret | 60.078.280 | 3.582.628 | 0 | 3.430.892 |
| **Total** | **160.389.205** | **9.554.778** | **1** | **9.168.685** |

Syarat skala terpenuhi melalui jumlah baris. File mencakup 91 tanggal penjemputan lokal pada 1 Januari–31 Maret 2024. [Laporan kualitas](reports/quality.json) menyimpan SHA-256, revisi, ukuran, jumlah dan alasan penolakan per partisi.

## Reproduksi dari akar proyek

Gunakan Python 3.12 dan sediakan ruang untuk file sementara DuckDB. Jalankan perintah berikut dalam satu environment.

```bash
python -m pip install -r requirements-dev.txt
python scripts/unduh_data.py
python -m src.pipeline
python -m pytest -q
```

Pengunduh memeriksa checksum sebelum mengganti berkas. Pipeline memproses partisi satu per satu dengan tiga thread, batas memori DuckDB 950 MB dan spill ke `data/tmp`. Pengulangan menimpa hasil secara atomik setelah validasi. Data individu dan direktori sementara diabaikan Git.

## Kebijakan kualitas

1. Hapus salinan identik atas semua kolom di dalam setiap partisi. Penjemputan harus berada pada tahun dan bulan nama berkas sehingga dua partisi tidak bisa meloloskan perjalanan yang sama.
2. Tolak waktu, zona asal, jarak, atau tagihan kosong. Periksa keunikan kamus lalu terima hanya lima borough NYC. Penjemputan di luar kota atau tanpa pemetaan dikeluarkan.
3. Gunakan durasi 60–10.800 detik, jarak lebih dari nol sampai 100 mil, dan tagihan lebih dari nol sampai USD 500. Abaikan nilai tak hingga dan NaN. Ini batas studi operasi reguler, sehingga pengembalian dana dan perjalanan ekstrem yang sah juga mungkin tersisih. Selisih waktu memakai jam lokal tercatat dan dapat bias saat transisi DST.
4. Catat satu alasan pertama per baris. Sebanyak 386.092 baris gugur setelah deduplikasi. Rekonsiliasi jumlah dan validasi kalender menghentikan pipeline jika hasil tidak konsisten.

## Kontrak agregat

`data/processed/hourly.parquet` berisi **8.648 kelompok teramati**. Satu baris memiliki kunci unik hari, jam, dan wilayah. Jam tanpa perjalanan tidak disimpan. Statistik uang, jarak, dan waktu untuk kelompok berisi kurang dari 10 perjalanan diganti null sebelum publikasi. Total volume tetap lengkap. Rata-rata dihitung dengan membagi jumlah agregat oleh jumlah perjalanan yang statistiknya tersedia. Terdapat 5.782 perjalanan pada kelompok kecil.

| Kolom | Tipe | Arti |
|---|---|---|
| `day` | DATE | Tanggal lokal New York |
| `hour` | UTINYINT | Jam penjemputan 0–23 |
| `borough` | VARCHAR | Wilayah penjemputan dari kamus TLC |
| `trips` | INTEGER | Banyak perjalanan yang memenuhi syarat |
| `cents` | BIGINT, nullable | Total tagihan tercatat dalam sen USD |
| `miles100` | BIGINT, nullable | Total jarak dalam satuan 0,01 mil |
| `seconds` | BIGINT, nullable | Total detik perjalanan |

TLC menerima data dari penyedia teknologi dan tidak menjamin semua isian akurat. Permintaan yang gagal mendapatkan taksi tidak tercatat. Tagihan mencakup komponen yang dilaporkan dan tidak mengukur pendapatan bersih pengemudi.
