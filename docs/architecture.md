# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Import Victory  
**Topik / Judul Produk Data:** LA 311 Public Service Analytics: Dashboard Analisis Persebaran dan Penanganan Pengaduan Masyarakat Berdasarkan Lokasi, Kategori, dan Waktu

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)


### 1.1 Latar Belakang Masalah
Layanan 311 merupakan salah satu saluran yang digunakan masyarakat Los Angeles untuk menyampaikan laporan dan permintaan layanan publik, seperti permasalahan kebersihan lingkungan, kerusakan fasilitas umum, penghapusan graffiti, serta permasalahan lampu jalan. Banyaknya laporan yang masuk setiap hari menghasilkan data dalam jumlah besar yang memuat informasi waktu pelaporan, jenis permasalahan, lokasi kejadian, instansi penanggung jawab, dan status penyelesaian.

Dataset LA 311 Service Requests 2024 memiliki sekitar 1,44 juta baris data sehingga diperlukan pendekatan analitik yang mampu mengolah dan menyajikan informasi secara efisien. Tanpa visualisasi yang terstruktur, pengguna akan kesulitan mengidentifikasi pola pengaduan, lokasi dengan jumlah laporan tertinggi, serta efektivitas penanganan layanan publik.

Oleh karena itu, dikembangkan produk data berupa dashboard analitik interaktif yang dapat mengolah data pengaduan masyarakat berdasarkan nama jalan, kategori permasalahan, waktu pelaporan, dan status penyelesaian. Dashboard ini diharapkan dapat membantu pengguna memahami persebaran permasalahan publik serta memperoleh wawasan berdasarkan data secara lebih cepat dan informatif.

### 1.2 Target Pengguna (Target Audience)
1. Pemerintah dan pemangku kebijakan daerah: Memantau persebaran pengaduan masyarakat dan menentukan wilayah yang memerlukan perhatian lebih.

2. Departemen layanan publik: Mengevaluasi jumlah laporan, kategori permasalahan, serta perkembangan penyelesaian pengaduan.

3. Analis data dan peneliti: Menganalisis pola pengaduan berdasarkan waktu, lokasi, dan jenis permasalahan.

4. Masyarakat umum: Memperoleh informasi mengenai permasalahan layanan publik yang sering dilaporkan di lingkungan Los Angeles.

### 1.3 Nilai Tambah & Wawasan Utama
Produk data ini memberikan nilai tambah melalui penyajian data pengaduan masyarakat dalam bentuk visualisasi interaktif yang mudah dipahami. Pengguna dapat memperoleh beberapa wawasan utama, antara lain:

- Mengidentifikasi nama jalan dengan jumlah pengaduan tertinggi.
- Mengetahui kategori permasalahan yang paling sering dilaporkan.
- Mengamati tren peningkatan dan penurunan laporan berdasarkan periode waktu.
- Membandingkan jumlah laporan berdasarkan status penyelesaian.
- Mengidentifikasi wilayah yang memiliki konsentrasi pengaduan tinggi.
- Mengevaluasi rata-rata waktu penyelesaian laporan berdasarkan kategori maupun instansi penanggung jawab.

Dengan wawasan tersebut, dashboard dapat mendukung proses pemantauan layanan publik dan membantu menentukan prioritas penanganan berdasarkan pola pengaduan yang tercatat.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | LA 311 Service Requests 2024 |
| **Sumber Resmi** | Los Angeles Open Data Portal |
| **Format Awal** | Parquet |
| **Ukuran Data** | 1.442.297 Baris - 142 MB |
| **Dimensi Waktu / Temporal** | Januari–Desember 2024, berdasarkan tanggal pembuatan laporan |
| **Fitur / Kolom Kunci** | SRNumber, CreatedDate, UpdatedDate, StreetName, Suffix, RequestType, Status, Owner, RequestSource, ClosedDate, Latitude, Longitude, ZipCode, NCName, APC |

---

## 3. Diagram Arsitektur Data & Aliran Informasi

Arsitektur produk data dirancang menggunakan DuckDB sebagai mesin kueri analitik, Polars sebagai alat transformasi data, Streamlit sebagai framework dashboard, dan Plotly sebagai library visualisasi.

Aliran pemrosesan data direncanakan sebagai berikut:

```mermaid
flowchart TD
    A[Dataset Mentah LA 311 2024<br/>Parquet - 1.44 Juta Baris] 
    --> B[DuckDB In-Process Analytics Engine]
    B -->|SQL Query dan Agregasi| C[Polars LazyFrame Transformation]
    C -->|Data Bersih dan Terstruktur| D[Processed Parquet Dataset]
    D --> E[Streamlit Caching Layer<br/>@st.cache_data]
    E --> F[Interactive UI Controls<br/>Sidebar dan Filter]
    F --> G[Plotly Express Visualization]
    G --> H[Hugging Face Spaces<br/>Live Dashboard]
```

Penjelasan komponen arsitektur:

1. Dataset Mentah: Menyimpan data laporan layanan publik dalam format Parquet.

2. DuckDB: Membaca dan menjalankan kueri SQL untuk proses agregasi dan analisis data dalam jumlah besar.

3. Polars: Melakukan pembersihan, transformasi, dan pembentukan fitur analitik.

4. Processed Parquet: Menyimpan data yang sudah dibersihkan agar tidak perlu mengulang seluruh proses transformasi.

5. Streamlit Caching: Menyimpan hasil kueri agar aplikasi lebih responsif ketika pengguna melakukan perubahan filter.

6. Plotly Express: Menghasilkan visualisasi interaktif seperti grafik tren, distribusi kategori, dan peta persebaran laporan.

7. Hugging Face Spaces: Menjadi platform deployment agar dashboard dapat diakses melalui browser.

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
DuckDB digunakan sebagai mesin analitik utama untuk membaca dan mengolah dataset Parquet secara langsung tanpa harus memuat seluruh data mentah ke dalam memori aplikasi.

Operasi analitik yang direncanakan meliputi:

- Membaca dataset Parquet menggunakan fungsi read_parquet().
- Menghitung jumlah seluruh laporan berdasarkan SRNumber.
- Mengelompokkan laporan berdasarkan StreetName dan RequestType.
- Menghitung distribusi laporan berdasarkan bulan dan tahun.
- Menghitung jumlah laporan berdasarkan Status.
- Menghitung rata-rata durasi penyelesaian menggunakan selisih ClosedDate dan CreatedDate.
- Melakukan agregasi berdasarkan wilayah dan instansi penanggung jawab.

Contoh kueri analitik DuckDB:

```bash
SELECT
    RequestType,
    COUNT(SRNumber) AS total_laporan
FROM read_parquet('data/raw/2024.parquet')
GROUP BY RequestType
ORDER BY total_laporan DESC;
```

### 4.2 Peran Polars (Transformasi Data)
Polars digunakan untuk melakukan transformasi data secara efisien dan mendukung pemrosesan berbasis LazyFrame.

Operasi transformasi yang direncanakan meliputi:

- Mengubah format tanggal laporan menjadi tipe datetime.
- Menangani nilai kosong pada kolom penting.
- Menggabungkan StreetName dan Suffix untuk membentuk nama jalan yang lebih lengkap.
- Membuat kolom turunan nilai_metrik dengan nilai 1.0 untuk setiap laporan.
- Membentuk kolom periode bulanan untuk analisis tren.
- Membuat fitur durasi penyelesaian berdasarkan ClosedDate dan CreatedDate.
- Mengelompokkan data berdasarkan kategori, lokasi, dan status.
- Menyimpan hasil transformasi dalam format Parquet.

### 4.3 Strategi Optimasi Memori & Caching Streamlit
Untuk menjaga performa aplikasi, digunakan beberapa strategi optimasi berikut:

1. Menggunakan format Parquet agar pembacaan data dapat dilakukan secara efisien.
2. Memanfaatkan DuckDB untuk menjalankan agregasi langsung pada file Parquet.
3. Menggunakan Polars LazyFrame agar transformasi dilakukan secara bertahap sesuai kebutuhan.
4. Menggunakan dekorator @st.cache_data untuk menyimpan hasil kueri analitik yang sering digunakan.
5. Menghindari penyimpanan seluruh dataset mentah pada st.session_state.
6. Membatasi jumlah baris yang ditampilkan pada tabel detail menggunakan pagination atau LIMIT.
7. Menyediakan hasil agregasi yang sudah disiapkan agar proses visualisasi tidak selalu membaca ulang seluruh dataset.

Dengan strategi tersebut, dashboard diharapkan tetap responsif ketika pengguna melakukan interaksi melalui berbagai filter.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - Total Reports: Jumlah keseluruhan laporan masyarakat.
   - Closed Reports: Jumlah laporan yang telah ditutup.
   - Open Reports: Jumlah laporan yang masih terbuka atau belum selesai.
   - Completion Rate: Persentase laporan yang telah diselesaikan.
2. **Filter Interaktif (Sidebar):**
   - Pemilihan stasiun/wilayah, slider rentang tanggal, filter kategori.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** Line chart jumlah laporan bulanan. Tren jumlah laporan berdasarkan hari. Moving average untuk melihat kecenderungan perubahan jumlah laporan. Perbandingan laporan masuk dan laporan selesai berdasarkan bulan.average.
   - **Tab 2 — Analisis Distribusi & Anomali:** Bar chart Top 10 jalan dengan jumlah pengaduan tertinggi. Donut chart distribusi kategori pengaduan. Stacked bar chart kategori berdasarkan status. Analisis kategori pengaduan berdasarkan nama jalan.
   - **Tab 3 — Peta Wilayah / Spasial:** Peta persebaran laporan berdasarkan koordinat latitude dan longitude. Distribusi laporan berdasarkan wilayah administratif. Identifikasi lokasi dengan konsentrasi laporan tinggi.
   - **Tab 4 — Tabel Data Detail:** Nomor identifikasi laporan. Tanggal laporan. Nama jalan. Jenis pengaduan. Status penanganan. Departemen penanggung jawab. Tanggal penyelesaian.

---


## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

| Anggota Tim | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------------------------------------|
| Mahasiswa 1 | Desain arsitektur, data pipeline, dan integrasi Dockerfile |
| Mahasiswa 2 | Penyusunan kueri analitik DuckDB dan optimasi partisi Parquet |
| Mahasiswa 1 & 2 | Desain antarmuka Streamlit, visualisasi Plotly, dan deployment ke HF Spaces |
