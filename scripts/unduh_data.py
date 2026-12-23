"""Skrip pengunduhan dataset mentah NYC Yellow Taxi Trip Records (Q1 2024) + Taxi Zone Lookup.

Penggunaan:
    python scripts/unduh_data.py
    python scripts/unduh_data.py --months 2024-01 2024-02 2024-03
    python scripts/unduh_data.py --force

Dataset disimpan di data/raw/ (diabaikan oleh .gitignore agar tidak masuk ke Git).
Skrip bersifat idempoten: file yang sudah ada dan ukurannya valid tidak diunduh ulang,
kecuali jika flag --force diberikan.
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_TRIP_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
DEFAULT_MONTHS = ["2024-01", "2024-02", "2024-03"]
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def download_file(url: str, dest: Path, force: bool = False) -> Path:
    """Mengunduh file secara atomik dari URL ke dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        size_mb = dest.stat().st_size / (1024 * 1024)
        print(f"[SKIP] {dest.name} sudah ada ({size_mb:.2f} MB).")
        return dest

    tmp_path = dest.with_suffix(dest.suffix + ".tmp")
    print(f"[DOWNLOAD] Mengunduh {url} -> {dest.name} ...")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "tugas2-abd-2026-pipeline/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_path, "wb") as f:
            total = resp.headers.get("Content-Length")
            total_bytes = int(total) if total else 0
            downloaded = 0
            chunk_size = 1024 * 1024  # 1 MB
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if total_bytes > 0:
                    pct = downloaded * 100.0 / total_bytes
                    print(
                        f"\r  Progress: {downloaded / (1024 * 1024):.1f} / "
                        f"{total_bytes / (1024 * 1024):.1f} MB ({pct:.1f}%)",
                        end="",
                        flush=True,
                    )
        print()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if tmp_path.exists():
            tmp_path.unlink()
        raise RuntimeError(f"Gagal mengunduh {url}: {exc}") from exc

    if not tmp_path.exists() or tmp_path.stat().st_size == 0:
        if tmp_path.exists():
            tmp_path.unlink()
        raise RuntimeError(f"File hasil unduhan kosong untuk {url}")

    os.replace(tmp_path, dest)
    size_mb = dest.stat().st_size / (1024 * 1024)
    print(f"[OK] Tersimpan {dest.name} ({size_mb:.2f} MB).")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Unduh dataset NYC Yellow Taxi Parquet dan lookup zona."
    )
    parser.add_argument(
        "--months",
        nargs="+",
        default=DEFAULT_MONTHS,
        help="Daftar bulan YYYY-MM (default: 2024-01 2024-02 2024-03)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=RAW_DIR,
        help="Direktori tujuan penyimpanan file mentah.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Paksa unduh ulang meskipun file sudah ada.",
    )
    args = parser.parse_args(argv)

    try:
        download_file(LOOKUP_URL, args.output_dir / "taxi_zone_lookup.csv", force=args.force)
        for month in args.months:
            filename = f"yellow_tripdata_{month}.parquet"
            download_file(f"{BASE_TRIP_URL}/{filename}", args.output_dir / filename, force=args.force)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print("[DONE] Semua file dataset mentah siap di", args.output_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
