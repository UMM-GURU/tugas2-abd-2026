# Daftar Fungsi Query Engine (`src/queries.py`)

Dokumen ini untuk menyambungkan fungsi kueri ke `app.py`. Semua fungsi membaca dataset
lewat DuckDB dan hanya mengembalikan hasil agregasi, bukan 1,6 juta baris mentah.

Penanggung jawab: Elvira (Query Engine / DuckDB).

## Cara pakai singkat

```python
from src.queries import FilterCuaca, kpi_ringkasan, tren_temporal, tambah_moving_average

f = FilterCuaca(
    wilayah=st.sidebar.multiselect("Wilayah", WILAYAH),
    kota=st.sidebar.multiselect("Kota", daftar_lokasi()["kota"].to_list()),
    tanggal_mulai=mulai,
    tanggal_akhir=akhir,
    kategori=st.sidebar.multiselect("Kategori cuaca", daftar_kategori()),
)

kpi = kpi_ringkasan(f)
df = tambah_moving_average(tren_temporal(f, "suhu", "hari", per_kota=True), jendela=7)
```

Catatan umum:

- **`FilterCuaca`** dibuat sekali dari nilai sidebar, lalu diberikan ke semua fungsi. Semua isian boleh
  kosong (`[]` atau `None`), artinya tidak difilter. List dari `st.multiselect` boleh langsung dimasukkan.
- **Data dibatasi ke 2021–2025** (waktu lokal). Rentang tanggal untuk slider: `TANGGAL_MIN` dan
  `TANGGAL_MAX` di `src/utils.py`.
- **Hasil berupa Polars DataFrame.** `st.dataframe` bisa langsung menampilkannya. Jika Plotly menolak,
  tambahkan `.to_pandas()`.
- **Semua fungsi kueri sudah di-cache** (`@st.cache_data(ttl=3600)`), jadi tidak perlu ditambah cache lagi
  di `app.py`.
- **Parameter `variabel`** memakai kunci berikut (didefinisikan di `VARIABEL`, `src/utils.py`):

| Kunci | Kolom | Satuan | Cara agregasi |
|-------|-------|--------|---------------|
| `suhu` | `suhu_c` | °C | rata-rata |
| `suhu_terasa` | `suhu_terasa_c` | °C | rata-rata |
| `curah_hujan` | `curah_hujan_mm` | mm | total (dibagi jumlah kota bila beberapa kota digabung) |
| `kelembapan` | `kelembapan_pct` | % | rata-rata |
| `tutupan_awan` | `tutupan_awan_pct` | % | rata-rata |
| `tekanan` | `tekanan_hpa` | hPa | rata-rata |
| `angin` | `kecepatan_angin_kmh` | km/jam | rata-rata |
| `hembusan_angin` | `hembusan_angin_kmh` | km/jam | rata-rata |

Untuk label dan satuan di grafik: `info_variabel("suhu")["label"]` dan `info_variabel("suhu")["satuan"]`.

## Pilihan filter (sidebar)

| Fungsi | Input | Output |
|--------|-------|--------|
| `daftar_lokasi()` | — | DataFrame 38 baris: `wilayah`, `kode_provinsi`, `provinsi`, `kota`, `zona_waktu`, `lat`, `lon` |
| `daftar_kategori()` | — | list kategori yang benar-benar ada di data (6 kategori; "Berkabut" dan "Badai Petir" tidak ada) |
| `profil_dataset()` | — | DataFrame hasil `SUMMARIZE`: statistik tiap kolom (min, max, rata-rata, jumlah null) |

Tips: untuk multiselect kota yang mengikuti wilayah terpilih,
`daftar_lokasi().filter(pl.col("wilayah").is_in(wilayah_terpilih))["kota"].to_list()`.

## Header: 4 kartu KPI

| Fungsi | Input | Output |
|--------|-------|--------|
| `kpi_ringkasan(f)` | `FilterCuaca` | dict (lihat di bawah) |

Kunci dict dan pemakaiannya di `st.metric`:

| Kartu | Kunci | Keterangan |
|-------|-------|------------|
| Suhu rata-rata | `suhu_rata`, `suhu_rata_delta` | delta = selisih dengan periode yang sama setahun sebelumnya; `None` jika tidak tersedia (misalnya filter mulai 2021) |
| Total curah hujan | `hujan_total_mm`, `hujan_per_kota_mm` | total semua kota terpilih, dan rata-rata per kota |
| Rekor suhu tertinggi | `suhu_maks`, `suhu_maks_kota`, `suhu_maks_waktu` | nilai, kota, dan waktunya (datetime) |
| Persentase jam hujan | `persen_jam_hujan` | persen jam dengan curah hujan > 0 mm |
| (tambahan) | `jumlah_jam`, `jumlah_kota` | jumlah baris dan kota sesuai filter |

Contoh:

```python
from src.utils import format_nilai, format_delta, format_persen

st.metric("Suhu rata-rata", format_nilai(kpi["suhu_rata"], "°C"),
          delta=format_delta(kpi["suhu_rata_delta"], "°C"))
st.metric("Persentase jam hujan", format_persen(kpi["persen_jam_hujan"]))
```

## Tab 1: Tren Temporal

| Fungsi | Input | Output |
|--------|-------|--------|
| `tren_temporal(f, variabel="suhu", interval="hari", per_kota=False)` | `interval`: `"jam"`, `"hari"`, `"minggu"`, `"bulan"`, `"tahun"` | DataFrame `periode`, [`kota`], `nilai` |
| `tambah_moving_average(df, jendela=7, kolom="nilai")` | hasil `tren_temporal` | df + kolom `ma_7` (dihitung per kota jika ada kolom `kota`) |
| `tambah_lag(df, lag=12, kolom="nilai")` | hasil `tren_temporal` | df + kolom `lag_12` dan `selisih_lag_12` |
| `peringkat_kota_bulanan(f, variabel="suhu", n=5)` | — | DataFrame `periode`, `kota`, `provinsi`, `nilai`, `peringkat` (Top-N kota tiap bulan) |
| `hujan_kumulatif_tahunan(f)` | — | DataFrame `kota`, `tahun`, `tanggal`, `hujan_mm`, `hujan_kumulatif_mm` |

Catatan:

- `per_kota=True` untuk membandingkan beberapa kota dalam satu grafik (`px.line(..., color="kota")`).
- Interval `"jam"` hanya untuk rentang tanggal pendek (misalnya ≤ 1 bulan), karena jumlah barisnya besar.
- Moving average 24 jam: `tren_temporal(f, "suhu", "jam")` lalu `tambah_moving_average(df, 24)`.
- Perbandingan dengan tahun lalu: `tren_temporal(f, "suhu", "bulan")` lalu `tambah_lag(df, 12)`.

## Tab 2: Distribusi & Anomali

| Fungsi | Input | Output |
|--------|-------|--------|
| `distribusi_per_provinsi(f, variabel="suhu")` | — | DataFrame `provinsi`, `minimum`, `q1`, `median`, `q3`, `maksimum`, `rata_rata` |
| `heatmap_jam_bulan(f, variabel="curah_hujan")` | — | DataFrame `jam` (0–23) lalu kolom `"1"`…`"12"` (bulan), berisi rata-rata |
| `kejadian_ekstrem(f, variabel="curah_hujan", persentil=0.99, arah="atas", batas=200)` | `arah`: `"atas"` (sangat tinggi) / `"bawah"` (sangat rendah) | DataFrame `waktu_lokal`, `provinsi`, `kota`, `nilai`, `rata_normal`, `z_score`, `ambang` |

Catatan:

- Box plot dihitung di DuckDB (tidak mengirim data mentah). Contoh Plotly:
  `go.Box(name=prov, q1=[q1], median=[median], q3=[q3], lowerfence=[minimum], upperfence=[maksimum])`.
  Untuk curah hujan, statistiknya dari **total harian**, karena kebanyakan jam bernilai 0 mm.
- Heatmap: `px.imshow(df.drop("jam").to_numpy(), x=df.columns[1:], y=df["jam"].to_list())`.
  Untuk curah hujan, nilainya rata-rata mm per jam.
- Kejadian ekstrem: nilai di atas persentil ke-99 data terfilter. `z_score` dihitung terhadap kondisi
  normal kota itu pada bulan dan jam yang sama selama 2021–2025, diurutkan dari yang paling menyimpang.

## Tab 3: Peta Wilayah

| Fungsi | Input | Output |
|--------|-------|--------|
| `ringkasan_per_kota(f, variabel="suhu")` | — | DataFrame `kota`, `provinsi`, `wilayah`, `lat`, `lon`, `nilai`, `jam_hujan_lebat` |

Contoh: `px.scatter_map(df, lat="lat", lon="lon", color="nilai", size="jam_hujan_lebat", hover_name="kota")`
(pada Plotly versi lama namanya `px.scatter_mapbox`). Untuk curah hujan, `nilai` = total hujan kota itu
selama periode filter.

## Tab 4: Tabel Data Detail

| Fungsi | Input | Output |
|--------|-------|--------|
| `data_detail(f, batas=10_000)` | — | DataFrame per jam (maks. 10.000 baris): waktu, zona waktu, provinsi, kota, semua variabel cuaca, kategori |
| `ringkasan_harian(f)` | — | DataFrame per hari per kota: suhu rata-rata/min/maks, total hujan, kelembapan, angin, jam hujan lebat |

Contoh tombol unduh:

```python
st.download_button("Unduh ringkasan (CSV)", ringkasan_harian(f).write_csv(),
                   "ringkasan_cuaca.csv", "text/csv")
```

## Fungsi bantu format (`src/utils.py`)

| Fungsi | Contoh |
|--------|--------|
| `format_angka(1665312)` | `"1.665.312"` |
| `format_nilai(27.354, "°C")` | `"27,4 °C"` |
| `format_persen(23.456)` | `"23,5%"` |
| `format_delta(0.23, "°C")` | `"+0,2 °C"` (untuk `delta` di `st.metric`; `None` jika kosong) |

## Fungsi yang tidak dipanggil dari dashboard

- `get_koneksi()`: dipakai otomatis oleh semua fungsi kueri.
- `buat_partisi_per_tahun()`: alat optimasi yang dijalankan manual. Hasil pengukurannya ada di
  [`benchmark_partisi.md`](benchmark_partisi.md); deployment tetap memakai file tunggal.