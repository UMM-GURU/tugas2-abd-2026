import json
import os
import re
from typing import Any, Dict, Union
import polars as pl


def format_rupiah(nilai: Union[int, float]) -> str:
    """Memformat nilai numerik menjadi representasi mata uang Rupiah Indonesia (Rp)."""
    if nilai is None:
        return "Rp 0"
    return f"Rp {nilai:,.0f}".replace(",", ".")


def format_angka_ringkas(angka: Union[int, float]) -> str:
    """Memformat angka besar menjadi notasi ringkas (K, M, B)."""
    if angka is None:
        return "0"
    abs_angka = abs(angka)
    if abs_angka >= 1_000_000_000:
        return f"{angka / 1_000_000_000:.2f} B"
    elif abs_angka >= 1_000_000:
        return f"{angka / 1_000_000:.2f} M"
    elif abs_angka >= 1_000:
        return f"{angka / 1_000:.1f} K"
    else:
        return f"{angka:,.0f}" if isinstance(angka, int) or angka.is_integer() else f"{angka:.2f}"


def ekstrak_kanal_dari_url(url: Union[str, None]) -> str:
    """Mengekstrak nama rubrik/kanal berita dari subdomain URL."""
    if not url:
        return "umum"
    match = re.match(r"https?://([^./]+)\.", url.strip().lower())
    if not match:
        return "umum"
    subdomain = match.group(1)
    return "umum" if subdomain in {"www", "m", "amp"} else subdomain


def muat_metrik_model(filepath: str = "docs/model_metrics.json") -> Dict[str, Any]:
    """Membaca hasil evaluasi model analitik lanjutan dari file JSON secara aman."""
    if not os.path.exists(filepath):
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def load_parquet_aman(filepath_glob: str) -> pl.DataFrame:
    """Membaca file Parquet menggunakan Polars scan lazy evaluation yang aman."""
    return pl.scan_parquet(filepath_glob).collect()