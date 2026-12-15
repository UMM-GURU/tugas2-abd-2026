"""Benchmark caching Streamlit: waktu kueri tanpa cache vs dengan cache.

Untuk setiap fungsi kueri yang dipakai dashboard:
- "Tanpa cache": cache fungsi dikosongkan dulu (fungsi.clear()), lalu fungsi dipanggil,
  sehingga DuckDB benar-benar menjalankan kuerinya.
- "Dengan cache": fungsi dipanggil lagi dengan filter yang sama, sehingga hasilnya
  diambil dari @st.cache_data tanpa menjalankan kueri.

Juga diukur waktu membuat koneksi DuckDB (get_koneksi, @st.cache_resource).
Hasil ditulis ke docs/benchmark_caching.md.

Jalankan dari folder repo (venv aktif, dataset sudah diunduh):
    python benchmark_caching.py
"""

from __future__ import annotations

import logging
import os

# Matikan peringatan "No runtime found" dari Streamlit agar output terminal bersih.
os.environ.setdefault("STREAMLIT_LOGGER_LEVEL", "error")

import platform  # noqa: E402
import statistics  # noqa: E402
import time  # noqa: E402
from datetime import date, datetime  # noqa: E402
from pathlib import Path  # noqa: E402

import duckdb  # noqa: E402

from src import queries as q  # noqa: E402

for nama_logger in list(logging.root.manager.loggerDict):
    if nama_logger.startswith("streamlit"):
        logging.getLogger(nama_logger).setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parent
LAPORAN = ROOT / "docs" / "benchmark_caching.md"
ULANGAN = 5

FILTER = {
    "Semua data (2021–2025)": q.FilterCuaca(),
    "Jawa, 2024": q.FilterCuaca(wilayah=["Jawa"], tanggal_mulai=date(2024, 1, 1), tanggal_akhir=date(2024, 12, 31)),
}

# (nama tampilan, fungsi ter-cache, argumen tambahan selain filter, bagian dashboard)
FUNGSI = [
    ("kpi_ringkasan", q.kpi_ringkasan, {}, "Header KPI"),
    ("tren_temporal (harian)", q.tren_temporal, {"variabel": "suhu", "interval": "hari"}, "Tab 1"),
    ("distribusi_per_provinsi", q.distribusi_per_provinsi, {"variabel": "suhu"}, "Tab 2"),
    ("heatmap_jam_bulan", q.heatmap_jam_bulan, {"variabel": "curah_hujan"}, "Tab 2"),
    ("kejadian_ekstrem", q.kejadian_ekstrem, {"variabel": "curah_hujan"}, "Tab 2"),
    ("ringkasan_per_kota", q.ringkasan_per_kota, {"variabel": "suhu"}, "Tab 3"),
    ("data_detail (10.000 baris)", q.data_detail, {}, "Tab 4"),
    ("ringkasan_harian (CSV)", q.ringkasan_harian, {}, "Tab 4"),
]


def ms(detik: float) -> float:
    return detik * 1000


def ukur_fungsi(fungsi, f: q.FilterCuaca, kwargs: dict) -> tuple[float, float]:
    """Median waktu (ms) tanpa cache dan dengan cache."""
    tanpa, dengan = [], []
    for _ in range(ULANGAN):
        fungsi.clear()
        mulai = time.perf_counter()
        fungsi(f, **kwargs)
        tanpa.append(ms(time.perf_counter() - mulai))

        mulai = time.perf_counter()
        fungsi(f, **kwargs)
        dengan.append(ms(time.perf_counter() - mulai))
    return statistics.median(tanpa), statistics.median(dengan)


def ukur_koneksi() -> tuple[float, float]:
    """Waktu membuat koneksi DuckDB baru vs mengambilnya dari @st.cache_resource."""
    baru, cache = [], []
    for _ in range(ULANGAN):
        q.get_koneksi.clear()
        mulai = time.perf_counter()
        q.get_koneksi()
        baru.append(ms(time.perf_counter() - mulai))

        mulai = time.perf_counter()
        q.get_koneksi()
        cache.append(ms(time.perf_counter() - mulai))
    return statistics.median(baru), statistics.median(cache)


def teks_ms(nilai: float) -> str:
    return f"{nilai:.1f}" if nilai >= 0.1 else "< 0.1"


def kali_lebih_cepat(tanpa: float, dengan: float) -> str:
    if dengan <= 0:
        return "-"
    return f"{tanpa / dengan:,.0f}×".replace(",", ".")


def main() -> None:
    if not q.DATA_PATH.exists():
        raise SystemExit(f"Dataset tidak ditemukan: {q.DATA_PATH}. Unduh dulu sesuai data/README.md.")

    print("Pemanasan (memuat file ke memori sistem) ...")
    for _, fungsi, kwargs, _ in FUNGSI:
        fungsi(q.FilterCuaca(), **kwargs)

    koneksi_baru, koneksi_cache = ukur_koneksi()
    print(f"  get_koneksi: baru {koneksi_baru:.1f} ms | dari cache {koneksi_cache:.3f} ms")

    hasil = {}
    for nama_filter, f in FILTER.items():
        print(f"\nFilter: {nama_filter}")
        baris = []
        for nama, fungsi, kwargs, bagian in FUNGSI:
            tanpa, dengan = ukur_fungsi(fungsi, f, kwargs)
            baris.append((nama, bagian, tanpa, dengan))
            print(f"  {nama:<28} tanpa cache {tanpa:8.1f} ms | dengan cache {dengan:7.2f} ms")
        hasil[nama_filter] = baris

    isi = [
        "# Benchmark Caching Streamlit",
        "",
        f"Dijalankan: {datetime.now():%d-%m-%Y %H:%M} · DuckDB {duckdb.__version__} · "
        f"{platform.system()} {platform.release()} · {os.cpu_count()} CPU thread",
        "",
        "Skrip: [`benchmark_caching.py`](../benchmark_caching.py). Setiap pengukuran diulang "
        f"{ULANGAN} kali; yang dicatat adalah **median** waktunya.",
        "",
        "- **Tanpa cache**: cache fungsi dikosongkan dulu (`fungsi.clear()`), jadi DuckDB benar-benar "
        "menjalankan kueri ke file Parquet. Ini yang dialami pengguna saat pertama kali memilih suatu filter.",
        "- **Dengan cache**: fungsi dipanggil lagi dengan filter yang sama, sehingga hasil diambil dari "
        "`@st.cache_data(ttl=3600)` tanpa menjalankan kueri. Ini yang dialami saat pengguna kembali ke "
        "filter yang sama, berpindah tab, atau saat pengguna lain memakai filter yang sama.",
        "",
        "## Koneksi DuckDB (`@st.cache_resource`)",
        "",
        "| Kondisi | Waktu (ms) |",
        "|---------|-----------:|",
        f"| Membuat koneksi baru | {koneksi_baru:.1f} |",
        f"| Mengambil koneksi dari cache | {teks_ms(koneksi_cache)} |",
        "",
    ]

    total = {}
    for nama_filter, baris in hasil.items():
        total_tanpa = sum(b[2] for b in baris)
        total_dengan = sum(b[3] for b in baris)
        total[nama_filter] = (total_tanpa, total_dengan)
        isi += [
            f"## Fungsi kueri (`@st.cache_data`) — filter: {nama_filter}",
            "",
            "| Fungsi | Bagian dashboard | Tanpa cache (ms) | Dengan cache (ms) | Lebih cepat |",
            "|--------|------------------|-----------------:|------------------:|------------:|",
        ]
        for nama, bagian, tanpa, dengan in baris:
            isi.append(
                f"| `{nama}` | {bagian} | {tanpa:.1f} | {teks_ms(dengan)} | {kali_lebih_cepat(tanpa, dengan)} |"
            )
        isi += [
            f"| **Total semua fungsi** | | **{total_tanpa:.1f}** | **{teks_ms(total_dengan)}** | "
            f"**{kali_lebih_cepat(total_tanpa, total_dengan)}** |",
            "",
        ]

    semua_tanpa = max(t[0] for t in total.values())
    semua_dengan = max(t[1] for t in total.values())
    lambat = max((b for baris in hasil.values() for b in baris), key=lambda b: b[2])
    isi += [
        "## Kesimpulan",
        "",
        f"Tanpa cache, menjalankan semua kueri dashboard butuh paling lama sekitar **{semua_tanpa:.0f} ms**. "
        f"Dengan cache, waktunya turun menjadi sekitar **{semua_dengan:.1f} ms** "
        f"({kali_lebih_cepat(semua_tanpa, semua_dengan)} lebih cepat), karena hasil kueri diambil dari memori "
        "tanpa membaca file Parquet lagi.",
        "",
        f"Kueri paling berat adalah `{lambat[0]}` ({lambat[2]:.0f} ms tanpa cache). "
        f"Koneksi DuckDB dibuat sekali ({koneksi_baru:.0f} ms) lalu dipakai ulang oleh semua pengguna.",
        "",
        "Karena DuckDB hanya membaca kolom dan baris yang dibutuhkan, kueri tanpa cache pun sudah cukup cepat. "
        "Caching membuat interaksi berulang (pindah tab, kembali ke filter sebelumnya, pengguna lain dengan "
        "filter yang sama) terasa instan, dan mengurangi beban CPU di HuggingFace Spaces.",
        "",
        "Catatan: pengukuran dilakukan setelah pemanasan, sehingga file Parquet sudah ada di memori sistem "
        "operasi. Waktu *tanpa cache* adalah waktu eksekusi kueri DuckDB; waktu *dengan cache* termasuk "
        "proses hashing argumen dan menyalin hasil dari cache Streamlit.",
        "",
    ]
    LAPORAN.parent.mkdir(exist_ok=True)
    LAPORAN.write_text("\n".join(isi), encoding="utf-8")
    print(f"\nLaporan ditulis ke {LAPORAN.relative_to(ROOT)}")


if __name__ == "__main__":
    main()