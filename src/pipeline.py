"""Build a compact, anonymous hourly cube, one monthly partition at a time."""
import calendar
import hashlib
import json
from datetime import date

import duckdb
import polars as pl

from scripts.unduh_data import DIGESTS, HF, RAW, REVISION, ROOT, digest

PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "data/reports"
BOROUGHS = ("Manhattan", "Queens", "Brooklyn", "Bronx", "Staten Island")


def aggregate_month(con, path, month):
    """Monthly attribution is exclusive. Remove exact copies across all TLC fields."""
    start = date(2024, month, 1)
    end = date(2024, month + 1, 1)
    # The schema and month boundaries are checked before any output is replaced.
    count = con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0]
    con.execute("""
        CREATE OR REPLACE TEMP TABLE classified AS
        WITH distinct_trips AS (SELECT DISTINCT * FROM read_parquet(?))
        SELECT tpep_pickup_datetime::DATE AS day,
               hour(tpep_pickup_datetime)::UTINYINT AS hour, z.Borough AS borough,
               try_cast(round(trip_distance * 100) AS BIGINT) AS miles100,
               try_cast(round(total_amount * 100) AS BIGINT) AS cents,
               date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) AS seconds,
               CASE
                 WHEN tpep_pickup_datetime IS NULL OR tpep_dropoff_datetime IS NULL
                   OR trip_distance IS NULL OR total_amount IS NULL OR PULocationID IS NULL
                     THEN 'missing'
                 WHEN tpep_pickup_datetime < ? OR tpep_pickup_datetime >= ? THEN 'outside_month'
                 WHEN z.Borough IS NULL OR z.Borough NOT IN (SELECT unnest(?)) THEN 'outside_nyc'
                 WHEN seconds NOT BETWEEN 60 AND 10800 THEN 'duration'
                 WHEN NOT isfinite(trip_distance) OR trip_distance <= 0 OR trip_distance > 100
                     THEN 'distance'
                 WHEN NOT isfinite(total_amount) OR total_amount <= 0 OR total_amount > 500
                     THEN 'amount'
                 ELSE 'valid'
               END AS reason
        FROM distinct_trips t LEFT JOIN zones z ON t.PULocationID = z.LocationID
    """, [str(path), start, end, list(BOROUGHS)])
    counts = dict(con.execute("SELECT reason, count(*) FROM classified GROUP BY 1").fetchall())
    duplicates = count - sum(counts.values())
    if duplicates < 0:
        raise ValueError("Periksa keunikan tabel zona")
    hourly = con.execute("""
        SELECT day, hour, borough, count(*)::INTEGER AS trips,
            CASE WHEN count(*) >= 10 THEN sum(cents)::BIGINT END AS cents,
            CASE WHEN count(*) >= 10 THEN sum(miles100)::BIGINT END AS miles100,
            CASE WHEN count(*) >= 10 THEN sum(seconds)::BIGINT END AS seconds
        FROM classified WHERE reason = 'valid'
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
    """).pl()
    valid = counts.pop("valid", 0)
    if not valid or valid != hourly["trips"].sum() or valid + duplicates + sum(counts.values()) != count:
        raise ValueError(f"Rekonsiliasi gagal untuk bulan {month}")
    return hourly, {"month": month, "rows": count, "exact_duplicates": duplicates,
                    "rejected": dict(sorted(counts.items())), "accepted": valid}


def validate_cube(cube):
    if cube.is_empty() or cube.select(pl.struct("day", "hour", "borough").is_duplicated().any()).item():
        raise ValueError("Agregat kosong atau kunci ganda")
    if cube.filter(
        ~pl.col("hour").is_between(0, 23) | ~pl.col("borough").is_in(BOROUGHS)
        | (pl.col("trips") <= 0)
        | pl.any_horizontal(pl.col(k).is_null() for k in ("day", "hour", "borough", "trips"))
        | pl.any_horizontal(pl.col(k).is_null() != (pl.col("trips") < 10)
                            for k in ("seconds", "cents", "miles100"))
    ).height:
        raise ValueError("Kunci, jumlah atau penyamaran statistik tidak sesuai")
    expected = sum(calendar.monthrange(2024, m)[1] for m in range(1, 4))
    if (cube["day"].n_unique() != expected or cube["day"].min() != date(2024, 1, 1)
            or cube["day"].max() != date(2024, 3, 31)):
        raise ValueError("Kalender triwulan tidak lengkap")


def main():
    PROCESSED.mkdir(exist_ok=True, parents=True)
    REPORTS.mkdir(exist_ok=True, parents=True)
    temp = ROOT / "data/tmp"
    temp.mkdir(exist_ok=True, parents=True)
    stats, parts = [], []
    with duckdb.connect(config={"threads": 3, "memory_limit": "950MB", "temp_directory": str(temp),
                                "preserve_insertion_order": False}) as con:
        zones = RAW / "zones.csv"
        con.execute("CREATE TABLE zones AS SELECT * FROM read_csv_auto(?)", [str(zones)])
        if con.execute("SELECT count(*) <> count(DISTINCT LocationID) FROM zones").fetchone()[0]:
            raise ValueError("LocationID pada kamus zona harus unik dan terisi")
        for month, expected in DIGESTS.items():
            path = RAW / f"yellow_tripdata_2024-{month}.parquet"
            if digest(path) != expected:
                raise ValueError(f"Partisi {month} berubah. Jalankan scripts/unduh_data.py")
            cube, quality = aggregate_month(con, path, int(month))
            quality.update({"bytes": path.stat().st_size, "sha256": expected})
            stats.append(quality)
            parts.append(cube)
            print(quality, flush=True)
    cube = pl.concat(parts).sort("day", "hour", "borough")
    validate_cube(cube)
    accepted = sum(item["accepted"] for item in stats)
    if accepted != cube["trips"].sum():
        raise ValueError("Jumlah perjalanan tidak cocok")
    report = {
        "dataset": HF, "revision": REVISION, "zone_sha256": digest(zones),
        "partitions": stats, "rows_input": sum(item["rows"] for item in stats),
        "bytes_input": sum(item["bytes"] for item in stats),
        "exact_duplicates": sum(item["exact_duplicates"] for item in stats),
        "rows_accepted": accepted, "hourly_cells": cube.height,
        "protected_trips": cube.filter(pl.col("trips") < 10)["trips"].sum(),
        "calendar_days": cube["day"].n_unique(),
    }
    if report["rows_input"] <= 1_000_000:
        raise ValueError("Cakupan dataset terlalu kecil")
    report["rows_rejected"] = report["rows_input"] - accepted - report["exact_duplicates"]
    # Portable checksum of a canonical CSV representation, independent of Parquet metadata.
    report["cube_sha256"] = hashlib.sha256(cube.write_csv().encode()).hexdigest()
    part = PROCESSED / "hourly.part"
    cube.write_parquet(part, compression="zstd")
    part.replace(PROCESSED / "hourly.parquet")
    (REPORTS / "quality.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print({k: v for k, v in report.items() if k != "partitions"})


if __name__ == "__main__":
    main()
