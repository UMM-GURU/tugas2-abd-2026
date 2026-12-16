"""Unduh partisi Q1 yang dipatok dan tabel zona TLC. Aman dijalankan ulang."""
import hashlib
import shutil
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
HF = "dknoxon/nyc-tlc-yellow-2024-25"
REVISION = "952bf70ac969c75e7d4682fe778ef0231764b9ae"
DIGESTS = {
    "01": "c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510",
    "02": "c76c43c18c6c6664080dd920baab4928988d5786a6b65980792ca7cd796f9f20",
    "03": "2d4cdc8fb96726cdd3803b13b02d2e61e71d45720aff0ebc693a8bdd1f249823",
}
ZONE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"


def digest(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def download(url, name, expected=None):
    destination = RAW / name
    if destination.exists() and expected and digest(destination) == expected:
        print(f"{name} terverifikasi", flush=True)
        return
    partial = destination.with_suffix(".part")
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "LintasKota-ABD/1.0"})
            with urlopen(request, timeout=90) as response, partial.open("wb") as out:
                shutil.copyfileobj(response, out, 1024 * 1024)
            if expected and digest(partial) != expected:
                raise ValueError(f"Checksum tidak cocok untuk {name}")
            if name.endswith(".csv") and b"LocationID" not in partial.read_bytes()[:90]:
                raise ValueError("Berkas zona TLC tidak valid")
            partial.replace(destination)
            print(name, destination.stat().st_size, digest(destination), flush=True)
            return
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
        finally:
            partial.unlink(missing_ok=True)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    download(ZONE_URL, "zones.csv", "1a99e105092230f8620f301edcca7f80d3080642ff404d28ed957d3fa222c8ed")
    for month, sha in DIGESTS.items():
        name = f"yellow_tripdata_2024-{month}.parquet"
        url = f"https://huggingface.co/datasets/{HF}/resolve/{REVISION}/year=2024/month={month}/{name}"
        download(url, name, sha)


if __name__ == "__main__":
    main()
