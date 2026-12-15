# Benchmark Caching Streamlit

Dijalankan: 15-12-2026 07:51 · DuckDB 2.0.1 · Windows 11 · 12 CPU thread

Skrip: [`benchmark_caching.py`](../benchmark_caching.py). Setiap pengukuran diulang 5 kali; yang dicatat adalah **median** waktunya.

- **Tanpa cache**: cache fungsi dikosongkan dulu (`fungsi.clear()`), jadi DuckDB benar-benar menjalankan kueri ke file Parquet. Ini yang dialami pengguna saat pertama kali memilih suatu filter.
- **Dengan cache**: fungsi dipanggil lagi dengan filter yang sama, sehingga hasil diambil dari `@st.cache_data(ttl=3600)` tanpa menjalankan kueri. Ini yang dialami saat pengguna kembali ke filter yang sama, berpindah tab, atau saat pengguna lain memakai filter yang sama.

## Koneksi DuckDB (`@st.cache_resource`)

| Kondisi | Waktu (ms) |
|---------|-----------:|
| Membuat koneksi baru | 50.4 |
| Mengambil koneksi dari cache | < 0.1 |

## Fungsi kueri (`@st.cache_data`) — filter: Semua data (2021–2025)

| Fungsi | Bagian dashboard | Tanpa cache (ms) | Dengan cache (ms) | Lebih cepat |
|--------|------------------|-----------------:|------------------:|------------:|
| `kpi_ringkasan` | Header KPI | 98.2 | 0.5 | 203× |
| `tren_temporal (harian)` | Tab 1 | 49.7 | 0.7 | 73× |
| `distribusi_per_provinsi` | Tab 2 | 94.0 | 0.8 | 123× |
| `heatmap_jam_bulan` | Tab 2 | 35.0 | 0.7 | 47× |
| `kejadian_ekstrem` | Tab 2 | 173.0 | 0.7 | 266× |
| `ringkasan_per_kota` | Tab 3 | 71.3 | 0.6 | 111× |
| `data_detail (10.000 baris)` | Tab 4 | 635.5 | 3.6 | 177× |
| `ringkasan_harian (CSV)` | Tab 4 | 202.6 | 21.0 | 10× |
| **Total semua fungsi** | | **1359.3** | **28.6** | **48×** |

## Fungsi kueri (`@st.cache_data`) — filter: Jawa, 2024

| Fungsi | Bagian dashboard | Tanpa cache (ms) | Dengan cache (ms) | Lebih cepat |
|--------|------------------|-----------------:|------------------:|------------:|
| `kpi_ringkasan` | Header KPI | 44.4 | 0.7 | 65× |
| `tren_temporal (harian)` | Tab 1 | 20.1 | 0.8 | 25× |
| `distribusi_per_provinsi` | Tab 2 | 23.4 | 0.8 | 29× |
| `heatmap_jam_bulan` | Tab 2 | 19.9 | 0.6 | 34× |
| `kejadian_ekstrem` | Tab 2 | 70.4 | 0.8 | 86× |
| `ringkasan_per_kota` | Tab 3 | 28.6 | 0.8 | 35× |
| `data_detail (10.000 baris)` | Tab 4 | 53.7 | 3.1 | 18× |
| `ringkasan_harian (CSV)` | Tab 4 | 39.8 | 1.0 | 39× |
| **Total semua fungsi** | | **300.3** | **8.6** | **35×** |

## Kesimpulan

Tanpa cache, menjalankan semua kueri dashboard butuh paling lama sekitar **1359 ms**. Dengan cache, waktunya turun menjadi sekitar **28.6 ms** (48× lebih cepat), karena hasil kueri diambil dari memori tanpa membaca file Parquet lagi.

Kueri paling berat adalah `data_detail (10.000 baris)` (635 ms tanpa cache). Koneksi DuckDB dibuat sekali (50 ms) lalu dipakai ulang oleh semua pengguna.

Karena DuckDB hanya membaca kolom dan baris yang dibutuhkan, kueri tanpa cache pun sudah cukup cepat. Caching membuat interaksi berulang (pindah tab, kembali ke filter sebelumnya, pengguna lain dengan filter yang sama) terasa instan, dan mengurangi beban CPU di HuggingFace Spaces.

Catatan: pengukuran dilakukan setelah pemanasan, sehingga file Parquet sudah ada di memori sistem operasi. Waktu *tanpa cache* adalah waktu eksekusi kueri DuckDB; waktu *dengan cache* termasuk proses hashing argumen dan menyalin hasil dari cache Streamlit.
