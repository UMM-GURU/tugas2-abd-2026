# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

Yang di-commit adalah **skrip untuk membuat data** (`src/pipeline.py`), bukan datanya. Seluruh isi `data/` diabaikan oleh `.gitignore`, kecuali file ini dan `data/external/indeks_iklim.csv` (lihat langkah B).

---

## Informasi Dataset Kelompok

- **Nama Dataset:** Nationwide Agroclimatic Dataset for Indonesia (versi 3)
- **Sumber Data:** Mendeley Data, https://data.mendeley.com/datasets/3pfbdbzfff (DOI: 10.17632/3pfbdbzfff.3). Data asal: Open-Meteo Historical Weather API, reanalisis ERA5-Seamless.
- **Lisensi:** CC BY 4.0. Atribusi wajib dicantumkan di dashboard dan README; distribusi ulang (mirror ke HF Datasets) diizinkan.
- **Ukuran File Mentah:** ZIP 76 MB. Sumber pipeline: 10 file `agroclimate_<tahun>.parquet` (± 1,5 MB per file).
- **Jumlah Baris:** **2.235.636 baris** (612 titik grid × 3.653 hari, 2016-01-01 s.d. 2025-12-31)
- **Format File:** Parquet (data) + CSV (metadata)
- **Kolom waktu / wilayah:** `date` (harian) / `grid_id` → provinsi (37) dan pulau (7)
- **Data pendukung:** indeks iklim bulanan dari NOAA Climate Prediction Center: ONI (ENSO) dan DMI (IOD)

---

## Struktur Folder Dataset

Semua dataset disimpan di dalam folder `data/` di repo. Hanya dua file yang masuk GitHub, yaitu yang bertanda ✅. Sisanya diabaikan oleh `.gitignore`, karena diunduh atau dibuat ulang oleh pipeline.

```text
tugas2-abd-2026/
└── data/
    ├── README.md                                   ✅ panduan ini
    │
    ├── unduhan/                                    1. ZIP dari Mendeley + hasil ekstraknya (langkah A)
    │   ├── Nationwide_Agroclimatic_Dataset_for_Indonesia.zip
    │   └── Nationwide Agroclimatic Dataset for Indonesia/
    │       ├── data/raw/agroclimate_2016.parquet … agroclimate_2025.parquet
    │       ├── data/processed/agroclimate_with_indicators.parquet
    │       └── metadata/grid_points_enriched.csv, indicator_definitions.csv, …
    │
    ├── external/                                   2. data tambahan dari luar dataset (langkah B)
    │   └── indeks_iklim.csv                        ✅ ONI + DMI bulanan 2016–2025, 120 baris
    │
    ├── sumber/                                     3. masukan pipeline (langkah A / pipeline.py --unduh)
    │   ├── agroclimate_2016.parquet … agroclimate_2025.parquet
    │   └── referensi/
    │       ├── grid_points_enriched.csv            provinsi, pulau, elevasi tiap titik grid
    │       ├── indicator_definitions.csv           definisi 12 indikator
    │       └── agroclimate_with_indicators.parquet pembanding untuk test indikator
    │
    ├── raw/tahun=2016/ … tahun=2025/part-0.parquet       4. hasil pipeline: data apa adanya + jejak asal
    ├── bersih/tahun=2016/ … tahun=2025/part-0.parquet    4. hasil pipeline: data bersih + 12 indikator
    ├── ditolak/tahun=2016/ … tahun=2025/part-0.parquet   4. hasil pipeline: nilai yang dikarantina + alasannya
    ├── agregat/                                          4. hasil pipeline: tabel yang dibaca dashboard
    │   ├── bulanan_prov.parquet    bulanan_pulau.parquet    harian_pulau.parquet
    │   ├── bulanan_grid.parquet    hujan_ekstrem.parquet    ref_wilayah.parquet
    │   ├── indeks_iklim.parquet
    │   └── prediksi_bulanan.parquet    metrik_model.parquet    (hasil src/model.py)
    └── manifest.json                                     4. catatan sha256 file sumber (pemrosesan inkremental)
```

| Folder | Isi | Diisi oleh | Masuk GitHub? |
|--------|-----|------------|:-------------:|
| 1. `unduhan/` | ZIP asli dari Mendeley dan hasil ekstraknya | Data Backend (@Xwafcode), manual, sekali saja | ❌ |
| 2. `external/` | `indeks_iklim.csv` (ONI + DMI) | @LeiXuanz1 & @Xwafcode, dari tabel NOAA CPC (diverifikasi manual) | ✅ |
| 3. `sumber/` | 10 file tahunan + file referensi, disalin dari `unduhan/` | Langkah A, atau `pipeline.py --unduh` dari HF Datasets | ❌ |
| 4. `raw/`, `bersih/`, `ditolak/`, `agregat/`, `manifest.json` | Hasil olahan | `python src/pipeline.py` dan `python src/model.py` | ❌ |

Folder 3 dan 4 juga disimpan di repo **HuggingFace Datasets** tim (`<akun-hf>/agroklimat-indonesia`) dengan nama folder yang sama. Folder 3 dipakai agar mesin CI, yang selalu mulai dari kosong, bisa mengunduh sumber data. Folder `bersih/` dan `agregat/` dibaca langsung oleh dashboard di Streamlit Community Cloud lewat `hf://`:

```text
<akun-hf>/agroklimat-indonesia      (HuggingFace Datasets)
├── sumber/          ← sama dengan data/sumber/   (diunggah sekali di langkah A)
├── bersih/          ← sama dengan data/bersih/   (diunggah setelah pipeline; dibaca dashboard untuk drill-down)
└── agregat/         ← sama dengan data/agregat/  (diunggah setelah pipeline; dibaca dashboard)
```

## Instruksi Pengunduhan & Penyiapan Data

### A. Sekali saja (Data Backend, @Xwafcode): membuat mirror di HF Datasets

Mendeley tidak menyediakan URL unduhan langsung yang stabil, sementara mesin CI selalu mulai dari kosong. Karena itu file sumber di-mirror sekali ke repo Dataset HF milik tim.

1. Buka https://data.mendeley.com/datasets/3pfbdbzfff, klik **Download All**, lalu simpan ZIP-nya di `data/unduhan/`.
2. Ekstrak, susun ke `data/sumber/`, lalu unggah ke HF Datasets:

```bash
mkdir -p data/unduhan data/sumber/referensi
unzip data/unduhan/Nationwide_Agroclimatic_Dataset_for_Indonesia.zip -d data/unduhan
SRC="data/unduhan/Nationwide Agroclimatic Dataset for Indonesia"

cp "$SRC"/data/raw/agroclimate_*.parquet                        data/sumber/
cp "$SRC"/metadata/grid_points_enriched.csv                     data/sumber/referensi/
cp "$SRC"/metadata/indicator_definitions.csv                    data/sumber/referensi/
cp "$SRC"/data/processed/agroclimate_with_indicators.parquet    data/sumber/referensi/

hf auth login                      # token dari huggingface.co/settings/tokens (akses write)
hf upload <akun-hf>/agroklimat-indonesia data/sumber sumber --repo-type dataset
```

### B. File indeks iklim: ONI (ENSO) dan DMI (IOD)

Kedua indeks diambil dari NOAA Climate Prediction Center untuk Januari 2016 – Desember 2025 (masing-masing 120 nilai), lalu disimpan sebagai **satu file** `data/external/indeks_iklim.csv` dengan kolom `tahun,bulan,oni,dmi`.

**File ini di-commit ke GitHub**, berbeda dengan dataset utama. Alasannya:
- Ukurannya hanya ± 3 KB (120 baris), jauh dari batas file besar.
- Isinya diambil dari tabel di halaman web NOAA, bukan dari file unduhan yang stabil, sehingga tidak bisa diunduh ulang otomatis oleh pipeline.
- Test di CI (`tests/test_agregat.py`, test 5) perlu membacanya, padahal mesin CI selalu mulai dari kosong.

Template `.gitignore` mengabaikan semua `*.csv`, jadi file ini dikecualikan secara eksplisit dengan baris `!data/external/indeks_iklim.csv`. File `.csv` lain tetap diabaikan.

Contoh isi:

```text
tahun,bulan,oni,dmi
2016,1,<nilai ONI DJF 2016>,<nilai DMI Jan 2016>
2016,2,<nilai ONI JFM 2016>,<nilai DMI Feb 2016>
...
2025,12,<nilai ONI NDJ 2025/26>,<nilai DMI Des 2025>
```

| Indeks | Sumber | Catatan penyalinan |
|--------|--------|--------------------|
| ONI | https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/oni/v6/ | Nilai musiman (DJF, JFM, …): pakai bulan tengahnya, yaitu DJF → Januari, JFM → Februari, dst. |
| DMI | https://www.cpc.ncep.noaa.gov/products/international/ocean_monitoring/indian/IODMI/DMI_month.html | Sudah per bulan (Jan–Des), salin langsung. Nilai beberapa bulan terakhir bisa direvisi CPC hingga dua bulan setelah terbit. |

**Cara menyalin dan memverifikasi:** ke-240 nilai diambil dengan bantuan AI dari tabel NOAA CPC, lalu dicocokkan satu per satu dengan tangkapan layar tabel di halaman NOAA yang diambil anggota tim (23 Des 2026): 120/120 nilai ONI dan 120/120 nilai DMI cocok. Jika nanti file ini diperbarui, cocokkan ulang setiap nilai yang berubah dengan tabel NOAA. `tests/test_agregat.py` (test 5) juga memeriksa jumlah baris, rentang nilai, dan peristiwa yang sudah diketahui.

- Versi ONI: ERSSTv6 (periode dasar 30 tahun terpusat, diperbarui tiap 5 tahun) · Tanggal unduh: 23 Des 2026
- Versi DMI: ERSSTv6 (CPC, klimatologi 1991–2020) · Tanggal unduh: 23 Des 2026

### C. Setiap anggota / CI: menjalankan pipeline

```bash
pip install -r requirements.txt

python src/pipeline.py --unduh     # unduh folder sumber/ dari HF Datasets ke data/sumber/
python src/pipeline.py             # proses tahun yang baru/berubah: raw -> bersih (+ditolak) -> agregat
python src/pipeline.py --paksa     # proses ulang semua tahun
python src/pipeline.py --mulai 2019 --sampai 2019   # reproduksi kecil satu tahun
python src/model.py                # latih model prakiraan -> agregat/prediksi_bulanan.parquet, metrik_model.parquet

python -m pytest -q                # semua test di tests/

# publikasikan hasil olahan agar bisa dibaca dashboard lewat hf://
hf upload <akun-hf>/agroklimat-indonesia data/bersih  bersih  --repo-type dataset
hf upload <akun-hf>/agroklimat-indonesia data/agregat agregat --repo-type dataset
```

Hasilnya tersimpan di folder 4 (lihat **Struktur Folder Dataset** di atas).

Mengunduh (`--unduh`) tidak memerlukan token karena dataset HF bersifat publik. Token hanya dibutuhkan untuk `hf upload`: jalankan `hf auth login` sekali dengan token tipe **Write**. Token tidak pernah ditulis di kode atau di-commit.

Jika skema sumber berubah (kolom wajib hilang), `pipeline.py` berhenti dengan pesan error yang jelas. Kode keluar terpisah per jenis kegagalan dan quality gate adalah fitur tambahan (lihat `docs/architecture.md` Bagian 3.1).

### D. Verifikasi cepat

```bash
python -c "import duckdb; print(duckdb.sql(\"SELECT COUNT(*), COUNT(DISTINCT grid_id), MIN(tanggal), MAX(tanggal) FROM read_parquet('data/bersih/**/*.parquet', hive_partitioning=true)\"))"
# Harus: 2235636 | 612 | 2016-01-01 | 2025-12-31
```

---

## Skema Struktur Kolom Data

### Sumber (`agroclimate_<tahun>.parquet`)

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `grid_id` | Utf8 | ID titik grid 0,5°, mis. `GRID_-06500_+106500` |
| `latitude`, `longitude` | Float64 | Koordinat titik grid |
| `date` | Datetime (ns) | Tanggal observasi harian |
| `temperature_2m_mean` / `_max` / `_min` | Float64 | Suhu udara 2 m harian (°C) |
| `precipitation_sum` | Float64 | Total hujan harian (mm) |
| `relative_humidity_2m_mean` | Int64 | Kelembapan relatif rata-rata (%) |
| `et0_fao_evapotranspiration` | Float64 | Evapotranspirasi acuan FAO-56 (mm), kebutuhan air tanaman acuan |

### Referensi (`grid_points_enriched.csv`)

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `grid_id` | Utf8 | Kunci join |
| `province` | Utf8 | Provinsi (37; DKI Jakarta tidak ada) |
| `island_group` | Utf8 | Kelompok pulau (7); 2 titik Kep. Aru salah label, dikoreksi di pipeline |
| `elevation_m` | Float64 | Ketinggian (m dpl) |

### Bersih (`data/bersih/`): yang dibaca dashboard

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `tanggal` | Date | Tanggal observasi |
| `grid_id`, `provinsi`, `pulau` | Utf8 | Lokasi |
| `hujan_mm` | Float64 | Curah hujan harian (mm) |
| `tmean`, `tmin`, `tmax` | Float64 | Suhu (°C); `tmax` NULL bila dikarantina |
| `hujan_30d`, `hujan_90d` | Float64 | Total hujan 30/90 hari terakhir (mm) |
| `hari_hujan_30d` | Float64 | Jumlah hari hujan (> 1 mm) dalam 30 hari terakhir |
| `periode_kering_hari` | Int32 | Hari kering (< 1 mm) berturut-turut hingga hari ini |
| `neraca_air_30d` | Float64 | Hujan − ET0 selama 30 hari (mm); negatif = defisit air |
| `flag_warmup` | Boolean | TRUE untuk tanggal < 30 Mar 2016 (jendela 90 hari belum penuh) |

Skema lengkap lapisan bersih dan agregat: lihat `docs/architecture.md` Bagian 3.2. Catatan kualitas data: lihat Bagian 2.1.
