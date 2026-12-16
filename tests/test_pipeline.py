from datetime import date

import duckdb
import polars as pl
import pytest

from src.pipeline import aggregate_month, validate_cube


def test_exact_dedup_and_priority_of_rejections(tmp_path):
    with duckdb.connect() as con:
        con.execute("CREATE TABLE zones AS SELECT 7 AS LocationID, 'Queens' AS Borough")
        con.execute("""
            CREATE TABLE sample AS
            SELECT TIMESTAMP '2024-01-04 12:00' AS tpep_pickup_datetime,
                   TIMESTAMP '2024-01-04 12:12' AS tpep_dropoff_datetime,
                   7 AS PULocationID, 2.0::DOUBLE AS trip_distance, 13.50::DOUBLE AS total_amount
        """)
        con.execute("INSERT INTO sample SELECT * FROM sample")
        con.execute("""
            INSERT INTO sample VALUES
            ('2024-01-03', '2024-01-03 00:15', 7, NULL, 15),
            ('2024-01-01', '2024-01-01 00:05', 7, 'NaN', 10),
            ('2024-01-03', '2024-01-03 00:15', 7, 1, -2),
            ('2024-01-03', '2024-01-03 00:15', 999, 1, 10),
            ('2024-02-01', '2024-02-01 00:01', 7, 2, 15),
            ('2024-01-01', '2024-01-01 00:00:59', 7, 1, 7)
        """)
        path = tmp_path / "sample.parquet"
        con.table("sample").write_parquet(str(path))
        result, audit = aggregate_month(con, path, 1)
        assert audit["rows"] == 8 and audit["exact_duplicates"] == 1
        assert audit["accepted"] == 1
        assert audit["rejected"] == dict(missing=1, amount=1, duration=1,
                                         outside_month=1, outside_nyc=1, distance=1)
        assert result.row(0) == (date(2024, 1, 4), 12, "Queens", 1, None, None, None)


def test_rollup_and_small_cell_protection(tmp_path):
    with duckdb.connect() as con:
        con.execute("CREATE TABLE zones AS SELECT 7 AS LocationID, 'Queens' AS Borough")
        path = tmp_path / "sample.parquet"
        con.sql("""
            SELECT TIMESTAMP '2024-02-29 10:00' + i * INTERVAL 1 SECOND AS tpep_pickup_datetime,
                   TIMESTAMP '2024-02-29 10:10' + i * INTERVAL 1 SECOND AS tpep_dropoff_datetime,
                   7 AS PULocationID, 2.5 AS trip_distance, 10.25 AS total_amount
            FROM range(10) AS t(i)
        """).write_parquet(str(path))
        result, _ = aggregate_month(con, path, 2)
        assert result.row(0) == (date(2024, 2, 29), 10, "Queens", 10, 10250, 2500, 6000)


def test_rejects_calendar_holes_and_duplicate_keys():
    day = pl.DataFrame({"day": [date(2024, 1, 1)], "hour": [12], "borough": ["Brooklyn"],
                        "trips": [4], "seconds": [None], "miles100": [None], "cents": [None]})
    with pytest.raises(ValueError, match="Kalender"):
        validate_cube(day)
    with pytest.raises(ValueError, match="ganda"):
        validate_cube(pl.concat([day, day]))
    with pytest.raises(ValueError, match="penyamaran"):
        validate_cube(day.with_columns(pl.lit(520).alias("seconds")))
