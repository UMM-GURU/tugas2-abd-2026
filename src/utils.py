"""Konstanta dan fungsi bantu untuk dashboard CuacaNusa.

Isi modul ini:
- Lokasi file dataset (lokal maupun di dalam container Docker).
- Daftar pilihan filter (wilayah, kategori cuaca) dan daftar variabel cuaca.
- Fungsi format angka gaya Indonesia (1.665.312 / 27,4 °C) untuk kartu KPI dan tabel.
"""

from __future__ import annotations

import math
import os
import shutil
import urllib.request
from datetime import date
from pathlib import Path
from typing import Optional, Union

Angka = Optional[Union[int, float]]

# ---------------------------------------------------------------------------
# Lokasi data
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent

# Bisa diganti lewat environment variable CUACA_PARQUET bila file disimpan di tempat lain.
DATA_PATH = Path(os.environ.get("CUACA_PARQUET", ROOT_DIR / "data" / "cuaca_indonesia.parquet"))

# Sumber unduhan dataset jika file lokal belum ada (misalnya di Streamlit Community Cloud,
# yang tidak menjalankan Dockerfile). Bisa diganti lewat environment variable CUACA_URL.
DATASET_URL = os.environ.get(
    "CUACA_URL",
    "https://huggingface.co/datasets/nurul2604/cuaca-indonesia/resolve/main/cuaca_indonesia.parquet",
)

# Folder hasil partisi per tahun (opsional, dibuat oleh queries.buat_partisi_per_tahun()).
PARTISI_PATH = ROOT_DIR / "data" / "partisi"

# ---------------------------------------------------------------------------
# Cakupan data dan pilihan filter
# ---------------------------------------------------------------------------
TANGGAL_MIN = date(2021, 1, 1)
TANGGAL_MAX = date(2025, 12, 31)

WILAYAH = [
    "Sumatera",
    "Jawa",
    "Bali & Nusa Tenggara",
    "Kalimantan",
    "Sulawesi",
    "Maluku",
    "Papua",
]

# Urutan dari yang paling ringan ke paling berat. Nilai sebenarnya di data bisa dicek
# dengan queries.daftar_kategori().
KATEGORI_CUACA = [
    "Cerah",
    "Berawan",
    "Berkabut",
    "Gerimis",
    "Hujan Ringan",
    "Hujan Sedang",
    "Hujan Lebat",
    "Badai Petir",
]
KATEGORI_HUJAN_LEBAT = "Hujan Lebat"

# agregasi "rata" -> rata-rata; agregasi "total" -> dijumlahkan (dipakai untuk curah hujan).
VARIABEL = {
    "suhu": {"kolom": "suhu_c", "label": "Suhu", "satuan": "°C", "agregasi": "rata"},
    "suhu_terasa": {"kolom": "suhu_terasa_c", "label": "Suhu Terasa", "satuan": "°C", "agregasi": "rata"},
    "curah_hujan": {"kolom": "curah_hujan_mm", "label": "Curah Hujan", "satuan": "mm", "agregasi": "total"},
    "kelembapan": {"kolom": "kelembapan_pct", "label": "Kelembapan", "satuan": "%", "agregasi": "rata"},
    "tutupan_awan": {"kolom": "tutupan_awan_pct", "label": "Tutupan Awan", "satuan": "%", "agregasi": "rata"},
    "tekanan": {"kolom": "tekanan_hpa", "label": "Tekanan Udara", "satuan": "hPa", "agregasi": "rata"},
    "angin": {"kolom": "kecepatan_angin_kmh", "label": "Kecepatan Angin", "satuan": "km/jam", "agregasi": "rata"},
    "hembusan_angin": {
        "kolom": "hembusan_angin_kmh",
        "label": "Hembusan Angin",
        "satuan": "km/jam",
        "agregasi": "rata",
    },
}


def info_variabel(kunci: str) -> dict:
    """Mengambil info variabel cuaca (kolom, label, satuan, cara agregasi).

    Fungsi ini juga menjadi pengaman: hanya nama kolom yang ada di VARIABEL yang
    boleh masuk ke teks SQL.

    Args:
        kunci: Salah satu kunci VARIABEL, misalnya "suhu" atau "curah_hujan".

    Returns:
        dict: Info variabel.

    Raises:
        ValueError: Jika kunci tidak dikenal.
    """
    if kunci not in VARIABEL:
        pilihan = ", ".join(VARIABEL)
        raise ValueError(f"Variabel '{kunci}' tidak dikenal. Pilihan: {pilihan}")
    return VARIABEL[kunci]


def cek_file_data() -> bool:
    """True jika file dataset sudah ada di DATA_PATH."""
    return DATA_PATH.exists()


def unduh_dataset(tujuan: Path = DATA_PATH, url: str = DATASET_URL, batas_detik: int = 120) -> Path:
    """Mengunduh dataset Parquet ke `tujuan` jika file itu belum ada.

    Dipakai otomatis oleh queries.get_koneksi(). Di laptop dan di Docker file biasanya
    sudah ada, jadi tidak ada yang diunduh. Di Streamlit Community Cloud file diunduh
    sekali (sekitar 26 MB) saat aplikasi pertama kali berjalan.

    File diunduh dulu ke nama sementara, lalu diganti nama setelah dipastikan berupa
    file Parquet, sehingga unduhan yang terputus tidak meninggalkan file rusak.

    Raises:
        RuntimeError: Jika isi yang diunduh bukan file Parquet.
    """
    if tujuan.exists():
        return tujuan
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    sementara = tujuan.with_name(f"{tujuan.stem}.unduhan{tujuan.suffix}")
    try:
        with urllib.request.urlopen(url, timeout=batas_detik) as respons, open(sementara, "wb") as berkas:
            shutil.copyfileobj(respons, berkas)
        with open(sementara, "rb") as berkas:
            if berkas.read(4) != b"PAR1":
                raise RuntimeError(f"Isi dari {url} bukan file Parquet.")
        sementara.replace(tujuan)
    finally:
        if sementara.exists():
            sementara.unlink()
    return tujuan


# ---------------------------------------------------------------------------
# Format angka gaya Indonesia
# ---------------------------------------------------------------------------
def _kosong(angka: Angka) -> bool:
    return angka is None or (isinstance(angka, float) and math.isnan(angka))


def format_angka(angka: Angka, desimal: int = 0) -> str:
    """Format angka dengan titik ribuan dan koma desimal.

    Contoh: format_angka(1665312) -> "1.665.312"; format_angka(27.35, 1) -> "27,4".
    """
    if _kosong(angka):
        return "-"
    teks = f"{angka:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def format_nilai(angka: Angka, satuan: str, desimal: int = 1) -> str:
    """Format angka beserta satuannya. Contoh: "27,4 °C", "85%", "12,3 km/jam"."""
    if _kosong(angka):
        return "-"
    pemisah = "" if satuan == "%" else " "
    return f"{format_angka(angka, desimal)}{pemisah}{satuan}"


def format_delta(angka: Angka, satuan: str = "", desimal: int = 1) -> Optional[str]:
    """Format selisih dengan tanda + / - untuk parameter `delta` di st.metric.

    Mengembalikan None jika selisih tidak tersedia, sehingga st.metric tidak
    menampilkan panah.
    """
    if _kosong(angka):
        return None
    tanda = "+" if angka > 0 else ""
    hasil = f"{tanda}{format_angka(angka, desimal)}"
    return f"{hasil} {satuan}".strip()


def format_persen(angka: Angka, desimal: int = 1) -> str:
    """Format persentase. Contoh: format_persen(23.456) -> "23,5%"."""
    return format_nilai(angka, "%", desimal)