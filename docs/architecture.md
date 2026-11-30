# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)
**Nama Tim:** 1. Khoirunnisa Alfita Hikmah                - 202310370311082
                   2. Maullana Ilham Ar Rosyiid Mariandi - 202310370311093
**Topik / Judul Produk Data:** **Pengembangan Dashboard Big Data untuk Analisis Tren, Pola Distribusi, dan Karakteristik Aktivitas Gempa Bumi Global**

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah

Gempa bumi merupakan fenomena alam yang dapat terjadi di berbagai wilayah dunia dan berpotensi menimbulkan kerusakan infrastruktur, kerugian ekonomi, serta ancaman terhadap keselamatan masyarakat. Data kejadian gempa bumi yang dikumpulkan dari berbagai wilayah dan periode waktu memiliki jumlah yang besar serta mencakup beragam informasi, seperti waktu kejadian, lokasi geografis, kedalaman, magnitudo, dan karakteristik seismik lainnya.

Dataset gempa bumi global memiliki potensi besar untuk digunakan dalam memahami pola aktivitas seismik. Namun, data dalam jumlah besar yang disajikan dalam bentuk tabel mentah sulit dianalisis secara manual, terutama untuk mengidentifikasi tren kejadian berdasarkan waktu, membandingkan aktivitas gempa antarwilayah, memahami distribusi magnitudo dan kedalaman, serta mengamati konsentrasi kejadian gempa secara geografis.

Kondisi tersebut menimbulkan kebutuhan terhadap sebuah platform analitik yang mampu mengolah data dalam skala besar serta menyajikan informasi secara interaktif, informatif, dan mudah dipahami. Visualisasi statis atau analisis yang hanya menggunakan sebagian kecil data dapat membatasi kemampuan pengguna dalam memperoleh gambaran menyeluruh mengenai aktivitas gempa bumi global.

Oleh karena itu, proyek ini mengembangkan **Dashboard Big Data untuk Analisis Tren, Pola Distribusi, dan Karakteristik Aktivitas Gempa Bumi Global**. Dashboard ini memanfaatkan teknologi Big Data Processing dan Data Visualization untuk mengolah jutaan catatan kejadian gempa menjadi informasi yang lebih terstruktur melalui grafik statistik, peta interaktif, filter data, dan ringkasan analitik.

Pengguna dapat mengeksplorasi data gempa berdasarkan rentang waktu, magnitudo, kedalaman, serta lokasi kejadian untuk memperoleh wawasan mengenai pola aktivitas seismik global. Pendekatan ini diharapkan dapat membantu proses eksplorasi data, mendukung kegiatan penelitian dan pembelajaran, serta meningkatkan pemahaman terhadap karakteristik aktivitas gempa bumi. Dashboard ini berfungsi sebagai alat analisis historis dan eksplorasi data, bukan sebagai sistem prediksi waktu terjadinya gempa.

### 1.2 Target Pengguna (Target Audience)

Dashboard ini dirancang untuk berbagai kelompok pengguna yang membutuhkan informasi aktivitas gempa bumi global dalam bentuk analitik yang mudah diakses, interaktif, dan informatif.

1. **Peneliti dan Akademisi**
   Membantu peneliti, dosen, dan mahasiswa dalam mengeksplorasi data seismik, mengamati tren historis, menganalisis distribusi magnitudo dan kedalaman, serta memperoleh referensi untuk penelitian geofisika dan kebencanaan.
2. **Pemangku Kepentingan Mitigasi Bencana**
   Memberikan gambaran aktivitas gempa berdasarkan wilayah dan periode tertentu yang dapat digunakan sebagai informasi pendukung dalam memahami karakteristik wilayah seismik serta perencanaan mitigasi dan kesiapsiagaan bencana.
3. **Data Analyst dan Data Scientist**
   Menjadi sarana eksplorasi dataset berukuran besar, pengujian query analitik, identifikasi pola data, agregasi statistik, dan pengembangan insight berbasis data.
4. **Mahasiswa dan Pelajar**
   Mendukung pembelajaran mengenai gempa bumi, analisis data, visualisasi geospasial, teknologi Big Data, serta pemahaman hubungan antara lokasi, kedalaman, magnitudo, dan frekuensi kejadian gempa.
5. Masyarakat Umum
   Menyediakan akses informasi yang mudah dipahami mengenai aktivitas gempa bumi di berbagai belahan dunia melalui visualisasi yang sederhana dan intuitif tanpa memerlukan pengetahuan teknis tentang pengolahan data.

Target utama produk: peneliti, mahasiswa, data analyst, serta pengguna yang tertarik pada informasi dan analisis aktivitas gempa bumi global.

### 1.3 Nilai Tambah & Wawasan Utama

Nilai tambah utama dari dashboard ini adalah kemampuannya mengubah jutaan data kejadian gempa bumi menjadi informasi analitik yang mudah dipahami, interaktif, serta mendukung eksplorasi data berdasarkan berbagai parameter. Dengan menggabungkan pemrosesan Big Data, visualisasi statistik, dan pemetaan geografis, pengguna tidak hanya melihat data kejadian gempa, tetapi juga dapat memahami pola dan karakteristik aktivitas seismik global.

Dashboard ini dirancang untuk menghasilkan beberapa wawasan utama sebagai berikut.

1. **Temporal Trend Analysis (Analisis Tren Waktu)**
   Mengetahui perubahan jumlah kejadian gempa dari tahun ke tahun, bulan ke bulan, serta mengidentifikasi periode dengan aktivitas gempa yang relatif tinggi atau rendah.
2. **Global Spatial Distribution (Distribusi Spasial Global)**
   Mengidentifikasi persebaran lokasi kejadian gempa di seluruh dunia melalui peta interaktif, sehingga pengguna dapat mengetahui wilayah dengan konsentrasi kejadian gempa yang tinggi.
3. **Magnitude & Depth Analysis (Analisis Magnitudo dan Kedalaman)**
   Memahami distribusi kekuatan gempa berdasarkan magnitudo serta karakteristik kedalaman kejadian, termasuk perbandingan gempa dangkal, menengah, dan dalam.
4. **Seismic Hospot Identific ation (Identifikasi Wilayah Aktivitas Tinggi)**
   Mengidentifikasi area yang memiliki konsentrasi kejadian gempa berdasarkan frekuensi, rentang magnitudo, dan periode waktu yang dipilih pengguna.
5. **Interactive Data Exploration (Eksplorasi Data Interaktif)**
   Memungkinkan pengguna melakukan filter berdasarkan tanggal, magnitudo, kedalaman, dan wilayah untuk memperoleh analisis yang lebih spesifik sesuai kebutuhan.

| Wawasan Dashboard                | Nilai/Keputusan yang Didukung                                 |
| :------------------------------- | ------------------------------------------------------------- |
| Data detail dan export           | Mendukung analisis lanjutan menggunakan data hasil filter     |
| Filter interaktif                | Mempersempit analisis untuk kebutuhan riset tertentu          |
| Top wilayah berdasarkan kejadian | Membandingkan wilayah dengan jumlah aktivitas gempa tertinggi |
| Analisis kedalaman               | Mengelompokkan karakteristik gempa berdasarkan kedalaman      |
| Peta persebaran global           | Mengetahui lokasi dan konsentrasi kejadian gempa              |
| Tren jumlah gempa per tahun      | Membandingkan perubahan frekuensi kejadian antarperiode       |
| Distribusi magnitudo             | Memahami sebaran kekuatan gempa yang tercatat                 |

Proyek **Pengembangan Dashboard Big Data untuk Analisis Tren, Pola Distribusi, dan Karakteristik Aktivitas Gempa Bumi Global** bertujuan membangun platform analitik interaktif untuk mengeksplorasi jutaan data kejadian gempa bumi global. Melalui penerapan teknologi Big Data Processing dan Data Visualization, dashboard mampu menyajikan informasi yang sebelumnya sulit dianalisis dari data mentah menjadi visualisasi tren waktu, peta persebaran gempa, analisis magnitudo dan kedalaman, serta identifikasi wilayah dengan aktivitas seismik tinggi. Produk ini diharapkan menjadi sarana pendukung eksplorasi data dan pengambilan keputusan berbasis informasi bagi peneliti, akademisi, data analyst, mahasiswa, dan masyarakat umum.

Konsep ini sejalan dengan layanan katalog gempa USGS yang menyediakan pencarian kejadian historis, peta interaktif, statistik, serta eksplorasi kejadian berdasarkan kriteria tertentu.

**“Making Millions of Earthquake Records Meaningful Through Big Data Analytics.”**

---

## 2. Sumber Dataset & Skala Data

| Parameter                          | Keterangan                                                                                                                                                                                        |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Nama Dataset**             | USGS Global Earthquake Catalog                                                                                                                                                                    |
| **Sumber Resmi**             | [huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog](https://huggingface.co/datasets/mnemoraorg/usgs-global-earthquake-catalog)                                                     |
| **Format Awal**              | CSV                                                                                                                                                                                               |
| **Ukuran Data**              | 527 MB                                                                                                                                                                                            |
| **Dimensi Waktu / Temporal** | 1 Januari 2001 – 25 Oktober 2025                                                                                                                                                                 |
| **Fitur / Kolom Kunci**      | `time`, `latitude`, `longitude`, `depth`, `mag`, `magType`, `place`, `type`, `status`, `nst`, `gap`, `rms`, `horizontalError`, `depthError`, `magError`, `magNst` |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

Gambarkan alur bagaimana data mengalir dari disk mentah hingga ke antarmuka pengguna:

![1796036820760](image/architecture/1796036820760.jpg)

```mermaid
flowchart TD
    A[Dataset Mentah >1M Baris Parquet/CSV] --> B[DuckDB In-Process Analytics Engine]
    B -->|Filter & Agregasi Cepat| C[Polars LazyFrame Transformation]
    C -->|Hasil Ringkas Terstruktur| D[Streamlit Caching Layer @st.cache_data]
    D --> E[Interactive UI Controls: Sidebar Widgets & Date Pickers]
    E --> F[Plotly Express / Altair Charts]
    F --> G[HuggingFace Spaces Live Web App]
```

---

## 4. Rencana Pemrosesan Data & Strategi Caching

Dalam pengembangan *Global Earthquake Analytics Dashboard*, pemrosesan data dirancang agar mampu menangani dataset gempa bumi global yang memiliki jutaan records secara efisien, tanpa menyebabkan penggunaan memori yang berlebihan atau memperlambat respons dashboard. Strategi yang digunakan mengombinasikan DuckDB sebagai SQL analytics engine, Polars untuk transformasi data, serta caching Streamlit untuk mengoptimalkan proses query dan interaksi pengguna.

### 4.1 Peran DuckDB (SQL Engine)

DuckDB digunakan sebagai mesin analitik utama untuk menjalankan operasi SQL terhadap dataset gempa bumi berukuran besar. Dataset yang telah melalui tahap preprocessing akan disimpan dalam format Parquet agar proses pembacaan data dapat dilakukan secara lebih efisien dibandingkan membaca keseluruhan file CSV berulang kali.

- Data akan dibaca secara langsung dari file Parquet menggunakan DuckDB, dengan memanfaatkan kemampuan *columnar storage* dan *predicate pushdown* untuk membaca hanya kolom serta baris yang diperlukan. Strategi ini mengurangi kebutuhan pemuatan seluruh dataset ke dalam RAM, terutama saat pengguna menerapkan filter berdasarkan waktu, magnitudo, kedalaman, atau wilayah.
- **Operasi analitik berat yang didelegasikan ke DuckDB:** DuckDB akan menangani proses agregasi dan analisis utama, meliputi:

1. `SUMMARIZE` dan `COUNT` untuk ringkasan statistik serta jumlah kejadian gempa.
2. Agregasi tahunan dan bulanan untuk mengidentifikasi tren aktivitas gempa.
3. `GROUP BY` berdasarkan wilayah, tipe gempa, magnitudo, dan kedalaman.
4. Window functions untuk menghitung tren kumulatif dan perbandingan aktivitas antarperiode.
5. Filtering data berdasarkan rentang tanggal, magnitudo, dan kedalaman.
6. Pengurutan data untuk menampilkan kejadian gempa dengan magnitudo tertinggi atau kedalaman tertentu.

Hasil query tersebut digunakan untuk menampilkan tren jumlah kejadian gempa, rata-rata magnitudo, dan magnitudo maksimum berdasarkan tahun, tanpa harus melakukan perhitungan manual terhadap seluruh records menggunakan Python.

### 4.2 Peran Polars (Transformasi Data)

Polars digunakan sebagai library data processing untuk melakukan transformasi data secara cepat dan efisien. Polars dipilih karena mendukung *lazy execution*, pemrosesan paralel, dan efisiensi penggunaan memori, sehingga cocok untuk mengolah dataset berukuran besar. 

Operasi transformasi yang dilakukan menggunakan Polars meliputi:

* **Data Cleaning:** Menghapus atau menangani records yang memiliki nilai kosong pada kolom penting seperti waktu, magnitudo, latitude, dan longitude.
* **Feature Engineering Temporal:** Membuat fitur tambahan berupa tahun, bulan, hari, dan jam kejadian gempa untuk mendukung analisis temporal.
* **Magnitude Classification:** Mengelompokkan kejadian gempa ke dalam kategori magnitudo, misalnya ringan, sedang, kuat, dan besar sesuai batas klasifikasi yang ditentukan dalam penelitian.
* **Moving Average:** Menghitung rata-rata pergerakan jumlah kejadian gempa berdasarkan periode tertentu untuk membantu mengidentifikasi tren aktivitas seismik.
* **Pivoting:** Mengubah struktur data menjadi format matriks atau tabel ringkasan untuk membandingkan aktivitas gempa berdasarkan wilayah, tahun, atau kategori magnitudo.
* **Lazy Processing:** Menggunakan scan_parquet() agar transformasi dilakukan secara lazy dan dapat dioptimalkan sebelum data benar-benar dieksekusi.

Transformasi ini menghasilkan data yang lebih terstruktur dan siap digunakan untuk visualisasi tren waktu, distribusi magnitudo, serta pemetaan geografis di dalam dashboard.

### 4.3 Strategi Optimasi Memori & Caching Streamlit

Strategi optimasi memori diterapkan untuk menjaga dashboard tetap responsif saat pengguna mengubah filter, berpindah halaman analitik, atau melakukan eksplorasi dataset. Mengingat dataset memiliki jutaan records, pemuatan seluruh data mentah ke dalam memori Streamlit secara terus-menerus dapat menyebabkan penggunaan RAM berlebihan dan waktu pemrosesan yang lebih lama. Strategi yang diterapkan meliputi:

1. **Caching Query dengan**`@st.cache_data`**:** Fungsi query dan proses transformasi yang membutuhkan waktu lama akan disimpan dalam cache, sehingga ketika pengguna menggunakan parameter yang sama, hasil tidak perlu dihitung ulang.
2. **Query-based Data Loading:** Dashboard hanya mengambil data yang dibutuhkan berdasarkan filter pengguna, seperti rentang waktu, magnitudo, kedalaman, dan wilayah.
3. **Lazy Processing:** Proses transformasi data menggunakan Polars Lazy API agar operasi dapat dioptimalkan sebelum dieksekusi.
4. **Menghindari penyimpanan dataset mentah pada Session State:** Dataset berukuran besar tidak akan disimpan secara langsung dalam `st.session_state`. Session State hanya digunakan untuk menyimpan informasi ringan seperti parameter filter, pilihan tab, atau konfigurasi tampilan.
5. **Pembatasan Data untuk Visualisasi:** Data yang ditampilkan pada grafik atau tabel akan dibatasi sesuai kebutuhan agar proses rendering tidak membebani browser pengguna.

Dengan caching tersebut, query yang menggunakan parameter tahun yang sama tidak perlu dieksekusi ulang selama hasilnya masih tersimpan di cache dan belum invalidasi.

- **Strategi pengelolaan memori pada depeloyment**

Dashboard direncanakan untuk deployment melalui Hugging Face Spaces. Oleh karena itu, aplikasi dirancang agar tidak mengandalkan pemuatan dataset mentah ke RAM secara penuh. Batas memori deployment perlu disesuaikan dengan resource Space yang tersedia, dan penggunaan RAM akan dioptimalkan melalui query selektif, caching, serta penyimpanan berbasis file Parquet.

| Strategi                      | Tujuan                                                  |
| ----------------------------- | ------------------------------------------------------- |
| DuckDB Query Engine           | Memproses agregasi data besar secara efisien            |
| Polars Lazy API               | Mengoptimalkan transformasi data sebelum eksekusi       |
| Parquet Storage               | Mengurangi overhead pembacaan dan penyimpanan           |
| `@st.cache_data`            | Mengurangi query berulang                               |
| Filtering sebelum visualisasi | Mengurangi jumlah records yang diproses dan ditampilkan |
| Session State minimal         | Menghindari duplikasi dataset besar di memori           |
| Data pagination               | Menjaga tabel data tetap ringan dan responsif           |

Kombinasi DuckDB, Polars, Parquet, dan Streamlit caching dirancang untuk menciptakan pipeline analitik yang efisien, scalable, dan responsif. DuckDB bertanggung jawab terhadap query serta agregasi data skala besar, Polars digunakan untuk transformasi dan feature engineering, sedangkan caching Streamlit mengurangi pemrosesan berulang ketika pengguna melakukan interaksi dengan dashboard. Strategi ini memungkinkan **Global Earthquake Analytics Dashboard** menangani dataset jutaan kejadian gempa secara lebih efisien, sekaligus mendukung eksplorasi data secara interaktif.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

Dashboard **Global Earthquake Analytics** dirancang dengan antarmuka yang interaktif, informatif, dan mudah digunakan untuk mengeksplorasi jutaan data kejadian gempa bumi global. Tampilan dashboard akan mengutamakan ringkasan metrik utama, filter dinamis, visualisasi temporal, analisis distribusi, peta geografis, serta tabel data detail.

1. **Header & Key Metrics KPI:**
   - 4 Kartu metrik ringkasan (Total data, rata-rata, rekor ekstrem, tren persentase).
     Pada bagian header, dashboard menampilkan nama produk, deskripsi singkat, serta empat kartu metrik utama (*Key Performance Indicators/KPI*) untuk memberikan gambaran umum aktivitas gempa berdasarkan filter yang sedang diterapkan.
2. **Filter Interaktif (Sidebar):**
   - Pemilihan stasiun/wilayah, slider rentang tanggal, filter kategori.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** Line chart interaktif dengan range slider dan moving average.
   - **Tab 2 — Analisis Distribusi & Anomali:** Box plot dan deteksi pencilan.
   - **Tab 3 — Peta Wilayah / Spasial:** Choropleth map sebaran provinsi atau scatter map koordinat stasiun.
   - **Tab 4 — Tabel Data Detail:** Tampilan cuplikan data terfilter dengan opsi download ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

| Anggota Tim | Tanggung Jawab Utama di Phase 1 - 4                                         |
| ----------- | --------------------------------------------------------------------------- |
| Mahasiswa 1 | Desain arsitektur, data pipeline, dan integrasi Dockerfile                  |
| Mahasiswa 2 | Penyusunan kueri analitik DuckDB dan optimasi partisi Parquet               |
| Mahasiswa 3 | Desain antarmuka Streamlit, visualisasi Plotly, dan deployment ke HF Spaces |
