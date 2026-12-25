"""Pipeline pemrosesan data skala besar NYC Yellow Taxi (Q1 2024) menggunakan DuckDB & Polars.

Menjalankan:
1. Validasi skema dan pembersihan out-of-core via DuckDB (>9 juta baris -> Parquet bersih).
2. Deduplikasi dan rekayasa fitur temporal, spasial (borough/zona), serta metrik tarif/kecepatan.
3. Agregasi ringan (daily, hourly, top routes) agar dashboard Streamlit tetap di bawah batas 1 GB RAM.
4. Deteksi anomali skala penuh (IQR DuckDB/Polars) dan IsolationForest (sampel berstrata Float32).
5. Pelatihan & evaluasi model ML Prediksi Tarif dan Durasi Perjalanan dengan Temporal Train/Test Split.

Penggunaan:
    python -m src.pipeline
"""

from __future__ import annotations

import argparse
import gc
import sys
import tempfile
import time
from pathlib import Path

import duckdb
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

TRAIN_MONTHS = ("2024-01", "2024-02")
TEST_MONTH = "2024-03"
TRAIN_SAMPLE_SIZE = 250_000
TEST_SAMPLE_SIZE = 100_000
IFOREST_SAMPLE_SIZE = 120_000


def validate_raw_inputs(raw_dir: Path) -> tuple[list[Path], Path]:
    """Memvalidasi keberadaan file Parquet dan lookup zona sebelum pipeline dijalankan."""
    trip_files = sorted(raw_dir.glob("yellow_tripdata_*.parquet"))
    lookup_file = raw_dir / "taxi_zone_lookup.csv"
    if not trip_files:
        raise FileNotFoundError(
            f"Tidak ditemukan file yellow_tripdata_*.parquet di {raw_dir}. "
            "Jalankan `python scripts/unduh_data.py` terlebih dahulu."
        )
    if not lookup_file.exists():
        raise FileNotFoundError(
            f"File {lookup_file} tidak ditemukan. Jalankan `python scripts/unduh_data.py`."
        )
    for f in trip_files:
        if f.stat().st_size == 0:
            raise ValueError(f"File mentah kosong/rusak: {f}")
    return trip_files, lookup_file


def build_clean_dataset(
    con: duckdb.DuckDBPyConnection,
    trip_glob: str,
    lookup_path: Path,
    processed_dir: Path,
) -> dict[str, int]:
    """Membersihkan dataset mentah secara out-of-core dengan DuckDB dan menulis trips_cleaned.parquet."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    lookup_sql = lookup_path.as_posix()
    cleaned_path = (processed_dir / "trips_cleaned.parquet").as_posix()

    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW raw_trips AS
        SELECT
            CAST(VendorID AS INTEGER) AS vendor_id,
            CAST(tpep_pickup_datetime AS TIMESTAMP) AS pickup_dt,
            CAST(tpep_dropoff_datetime AS TIMESTAMP) AS dropoff_dt,
            CAST(passenger_count AS DOUBLE) AS passenger_count,
            CAST(trip_distance AS DOUBLE) AS trip_distance,
            CAST(PULocationID AS INTEGER) AS pu_location_id,
            CAST(DOLocationID AS INTEGER) AS do_location_id,
            CAST(payment_type AS INTEGER) AS payment_type,
            CAST(fare_amount AS DOUBLE) AS fare_amount,
            CAST(tip_amount AS DOUBLE) AS tip_amount,
            CAST(tolls_amount AS DOUBLE) AS tolls_amount,
            CAST(total_amount AS DOUBLE) AS total_amount
        FROM read_parquet('{trip_glob}', union_by_name=true);
    """)

    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW zone_lookup AS
        SELECT
            CAST(LocationID AS INTEGER) AS location_id,
            COALESCE(NULLIF(TRIM(Borough), ''), 'Unknown') AS borough,
            COALESCE(NULLIF(TRIM(Zone), ''), 'Unknown') AS zone,
            COALESCE(NULLIF(TRIM(service_zone), ''), 'Unknown') AS service_zone
        FROM read_csv_auto('{lookup_sql}', header=true);
    """)

    raw_count = con.execute("SELECT COUNT(*) FROM raw_trips").fetchone()[0]
    valid_time_count = con.execute("""
        SELECT COUNT(*) FROM raw_trips
        WHERE pickup_dt >= TIMESTAMP '2024-01-01 00:00:00'
          AND pickup_dt < TIMESTAMP '2024-04-01 00:00:00'
          AND dropoff_dt > pickup_dt
          AND epoch(dropoff_dt - pickup_dt) / 60.0 BETWEEN 1.0 AND 180.0
    """).fetchone()[0]

    valid_metrics_count = con.execute("""
        SELECT COUNT(*) FROM raw_trips
        WHERE pickup_dt >= TIMESTAMP '2024-01-01 00:00:00'
          AND pickup_dt < TIMESTAMP '2024-04-01 00:00:00'
          AND dropoff_dt > pickup_dt
          AND epoch(dropoff_dt - pickup_dt) / 60.0 BETWEEN 1.0 AND 180.0
          AND trip_distance > 0.1 AND trip_distance <= 100.0
          AND fare_amount > 0.0 AND fare_amount <= 500.0
          AND total_amount > 0.0 AND total_amount <= 600.0
          AND tip_amount >= 0.0 AND tolls_amount >= 0.0
          AND passenger_count IS NOT NULL AND passenger_count BETWEEN 1 AND 6
    """).fetchone()[0]

    # Join dengan zone lookup & deduplikasi out-of-core lalu tulis ke Parquet ZSTD
    con.execute(f"""
        COPY (
            WITH filtered AS (
                SELECT
                    r.vendor_id,
                    r.pickup_dt,
                    r.dropoff_dt,
                    CAST(r.pickup_dt AS DATE) AS tanggal,
                    strftime(r.pickup_dt, '%Y-%m') AS bulan,
                    CAST(EXTRACT(HOUR FROM r.pickup_dt) AS INTEGER) AS jam,
                    CAST(EXTRACT(ISODOW FROM r.pickup_dt) AS INTEGER) AS hari_idx,
                    CASE CAST(EXTRACT(ISODOW FROM r.pickup_dt) AS INTEGER)
                        WHEN 1 THEN 'Senin'
                        WHEN 2 THEN 'Selasa'
                        WHEN 3 THEN 'Rabu'
                        WHEN 4 THEN 'Kamis'
                        WHEN 5 THEN 'Jumat'
                        WHEN 6 THEN 'Sabtu'
                        ELSE 'Minggu'
                    END AS hari_nama,
                    CAST(EXTRACT(ISODOW FROM r.pickup_dt) >= 6 AS BOOLEAN) AS is_weekend,
                    r.pu_location_id,
                    r.do_location_id,
                    pu.borough AS pu_borough,
                    pu.zone AS pu_zone,
                    doz.borough AS do_borough,
                    doz.zone AS do_zone,
                    CAST(r.passenger_count AS INTEGER) AS passenger_count,
                    ROUND(r.trip_distance, 2) AS trip_distance,
                    ROUND(epoch(r.dropoff_dt - r.pickup_dt) / 60.0, 2) AS duration_min,
                    ROUND(r.trip_distance / (epoch(r.dropoff_dt - r.pickup_dt) / 3600.0), 2) AS speed_mph,
                    ROUND(r.fare_amount, 2) AS fare_amount,
                    ROUND(r.tip_amount, 2) AS tip_amount,
                    ROUND(r.tolls_amount, 2) AS tolls_amount,
                    ROUND(r.total_amount, 2) AS total_amount,
                    ROUND(r.tip_amount * 100.0 / r.fare_amount, 2) AS tip_pct,
                    CASE r.payment_type
                        WHEN 1 THEN 'Kartu Kredit'
                        WHEN 2 THEN 'Tunai'
                        ELSE 'Lainnya'
                    END AS payment_label,
                    CASE
                        WHEN r.trip_distance < 2.0 THEN 'Dekat (<2 mi)'
                        WHEN r.trip_distance < 5.0 THEN 'Sedang (2-5 mi)'
                        WHEN r.trip_distance < 15.0 THEN 'Jauh (5-15 mi)'
                        ELSE 'Sangat Jauh (>15 mi)'
                    END AS kategori_jarak
                FROM raw_trips r
                INNER JOIN zone_lookup pu ON r.pu_location_id = pu.location_id
                INNER JOIN zone_lookup doz ON r.do_location_id = doz.location_id
                WHERE r.pickup_dt >= TIMESTAMP '2024-01-01 00:00:00'
                  AND r.pickup_dt < TIMESTAMP '2024-04-01 00:00:00'
                  AND r.dropoff_dt > r.pickup_dt
                  AND epoch(r.dropoff_dt - r.pickup_dt) / 60.0 BETWEEN 1.0 AND 180.0
                  AND r.trip_distance > 0.1 AND r.trip_distance <= 100.0
                  AND r.fare_amount > 0.0 AND r.fare_amount <= 500.0
                  AND r.total_amount > 0.0 AND r.total_amount <= 600.0
                  AND r.tip_amount >= 0.0 AND r.tolls_amount >= 0.0
                  AND r.passenger_count IS NOT NULL AND r.passenger_count BETWEEN 1 AND 6
                  AND pu.borough NOT IN ('Unknown', 'N/A')
                  AND doz.borough NOT IN ('Unknown', 'N/A')
            )
            SELECT DISTINCT *
            FROM filtered
            WHERE speed_mph BETWEEN 0.5 AND 85.0
        ) TO '{cleaned_path}' (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 250000);
    """)

    clean_count = con.execute(f"SELECT COUNT(*) FROM read_parquet('{cleaned_path}')").fetchone()[0]

    quality_df = pl.DataFrame(
        {
            "urutan": [1, 2, 3, 4],
            "tahap": [
                "Data Mentah (Q1 2024)",
                "Lolos Filter Waktu & Durasi (1-180 mnt)",
                "Lolos Filter Jarak, Tarif & Penumpang",
                "Bersih Final (Valid Zona, Kecepatan & Deduplikasi)",
            ],
            "jumlah_baris": [
                int(raw_count),
                int(valid_time_count),
                int(valid_metrics_count),
                int(clean_count),
            ],
            "persentase_tersisa": [
                100.0,
                round(valid_time_count * 100.0 / max(raw_count, 1), 2),
                round(valid_metrics_count * 100.0 / max(raw_count, 1), 2),
                round(clean_count * 100.0 / max(raw_count, 1), 2),
            ],
        }
    )
    quality_df.write_parquet(processed_dir / "data_quality_stats.parquet")

    return {
        "raw_count": int(raw_count),
        "valid_time_count": int(valid_time_count),
        "valid_metrics_count": int(valid_metrics_count),
        "clean_count": int(clean_count),
    }


def build_aggregations(con: duckdb.DuckDBPyConnection, processed_dir: Path) -> None:
    """Membuat tabel agregasi ringan (daily, hourly, top routes) dengan DuckDB & Polars."""
    cleaned_path = (processed_dir / "trips_cleaned.parquet").as_posix()

    # 1. Agregasi harian x borough x payment x kategori_jarak
    daily_path = (processed_dir / "trips_daily_agg.parquet").as_posix()
    con.execute(f"""
        COPY (
            SELECT
                tanggal,
                bulan,
                pu_borough AS wilayah,
                payment_label,
                kategori_jarak,
                COUNT(*) AS trip_count,
                ROUND(SUM(fare_amount), 2) AS sum_fare,
                ROUND(SUM(tip_amount), 2) AS sum_tip,
                ROUND(SUM(total_amount), 2) AS sum_total,
                ROUND(SUM(trip_distance), 2) AS sum_distance,
                ROUND(SUM(duration_min), 2) AS sum_duration,
                ROUND(SUM(speed_mph), 2) AS sum_speed,
                ROUND(MIN(fare_amount), 2) AS min_fare,
                ROUND(MAX(fare_amount), 2) AS max_fare,
                ROUND(QUANTILE_CONT(fare_amount, 0.5), 2) AS p50_fare,
                ROUND(QUANTILE_CONT(fare_amount, 0.95), 2) AS p95_fare
            FROM read_parquet('{cleaned_path}')
            GROUP BY 1, 2, 3, 4, 5
            ORDER BY 1, 3, 4, 5
        ) TO '{daily_path}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """)

    # 2. Agregasi pola per jam x hari x borough x payment
    hourly_path = (processed_dir / "trips_hourly_agg.parquet").as_posix()
    con.execute(f"""
        COPY (
            SELECT
                bulan,
                pu_borough AS wilayah,
                hari_idx,
                hari_nama,
                is_weekend,
                jam,
                payment_label,
                COUNT(*) AS trip_count,
                ROUND(SUM(fare_amount), 2) AS sum_fare,
                ROUND(SUM(tip_amount), 2) AS sum_tip,
                ROUND(SUM(total_amount), 2) AS sum_total,
                ROUND(SUM(trip_distance), 2) AS sum_distance,
                ROUND(SUM(duration_min), 2) AS sum_duration,
                ROUND(SUM(speed_mph), 2) AS sum_speed
            FROM read_parquet('{cleaned_path}')
            GROUP BY 1, 2, 3, 4, 5, 6, 7
            ORDER BY 1, 2, 3, 6
        ) TO '{hourly_path}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """)

    # 3. Top 500 rute pickup -> dropoff zona
    route_path = (processed_dir / "trips_route_top.parquet").as_posix()
    con.execute(f"""
        COPY (
            SELECT
                pu_borough,
                pu_zone,
                do_borough,
                do_zone,
                COUNT(*) AS trip_count,
                ROUND(AVG(fare_amount), 2) AS avg_fare,
                ROUND(AVG(trip_distance), 2) AS avg_distance,
                ROUND(AVG(duration_min), 2) AS avg_duration,
                ROUND(SUM(total_amount), 2) AS total_revenue
            FROM read_parquet('{cleaned_path}')
            GROUP BY 1, 2, 3, 4
            ORDER BY trip_count DESC
            LIMIT 500
        ) TO '{route_path}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """)

    # 4. Ringkasan distribusi tarif per borough & kategori jarak untuk box/violin summary
    # Memanfaatkan Polars lazy scan untuk memverifikasi validasi non-null pada agregasi
    df_daily = pl.scan_parquet(daily_path).collect()
    assert df_daily.null_count().sum_horizontal().item() == 0, "Agregasi harian mengandung null!"


def run_anomaly_detection(con: duckdb.DuckDBPyConnection, processed_dir: Path) -> None:
    """Deteksi anomali skala penuh (IQR via DuckDB/Polars) + IsolationForest (sampel Float32)."""
    cleaned_path = (processed_dir / "trips_cleaned.parquet").as_posix()

    # 1. Hitung batas IQR untuk tarif per mil & kecepatan pada seluruh dataset bersih
    bounds = con.execute(f"""
        SELECT
            QUANTILE_CONT(fare_amount / trip_distance, 0.25) AS q1_fpm,
            QUANTILE_CONT(fare_amount / trip_distance, 0.75) AS q3_fpm,
            QUANTILE_CONT(speed_mph, 0.25) AS q1_spd,
            QUANTILE_CONT(speed_mph, 0.75) AS q3_spd
        FROM read_parquet('{cleaned_path}')
    """).fetchone()
    q1_fpm, q3_fpm, q1_spd, q3_spd = bounds
    upper_fpm = q3_fpm + 1.5 * (q3_fpm - q1_fpm)
    upper_spd = q3_spd + 1.5 * (q3_spd - q1_spd)

    anomaly_summary_path = (processed_dir / "anomaly_summary.parquet").as_posix()
    con.execute(f"""
        COPY (
            WITH flagged AS (
                SELECT
                    bulan,
                    pu_borough AS wilayah,
                    jam,
                    (fare_amount / trip_distance) > {upper_fpm} AS is_fare_anom,
                    speed_mph > {upper_spd} AS is_speed_anom,
                    (speed_mph < 3.0 AND duration_min >= 30.0) AS is_congestion_anom
                FROM read_parquet('{cleaned_path}')
            )
            SELECT
                bulan,
                wilayah,
                jam,
                COUNT(*) AS total_trips,
                SUM(CAST(is_fare_anom AS INTEGER)) AS anom_tarif_tinggi,
                SUM(CAST(is_speed_anom AS INTEGER)) AS anom_kecepatan_tinggi,
                SUM(CAST(is_congestion_anom AS INTEGER)) AS anom_macet_ekstrem,
                SUM(CAST((is_fare_anom OR is_speed_anom OR is_congestion_anom) AS INTEGER)) AS total_anomali
            FROM flagged
            GROUP BY 1, 2, 3
            ORDER BY 1, 2, 3
        ) TO '{anomaly_summary_path}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """)

    # 2. Sampel berstrata untuk IsolationForest (hemat memori dengan Float32)
    df_sample = con.sql(f"""
        SELECT
            bulan,
            pu_borough AS wilayah,
            pu_zone,
            do_zone,
            jam,
            CAST(trip_distance AS FLOAT) AS trip_distance,
            CAST(duration_min AS FLOAT) AS duration_min,
            CAST(fare_amount AS FLOAT) AS fare_amount,
            CAST(tip_amount AS FLOAT) AS tip_amount,
            CAST(speed_mph AS FLOAT) AS speed_mph,
            CAST(fare_amount / trip_distance AS FLOAT) AS fare_per_mile
        FROM read_parquet('{cleaned_path}')
        USING SAMPLE {IFOREST_SAMPLE_SIZE} ROWS (RESERVOIR, 42);
    """).pl()

    feature_cols = ["trip_distance", "duration_min", "fare_amount", "tip_amount", "speed_mph", "jam"]
    X = df_sample.select(feature_cols).to_numpy().astype(np.float32)

    iso = IsolationForest(
        n_estimators=100,
        contamination=0.03,
        max_samples=2048,
        random_state=42,
        n_jobs=-1,
    )
    preds = iso.fit_predict(X)
    scores = -iso.decision_function(X)  # makin tinggi makin anomali

    df_scored = df_sample.with_columns(
        [
            pl.Series("anomaly_score", np.round(scores, 4)),
            pl.Series("is_iforest_anomaly", preds == -1),
        ]
    ).with_columns(
        pl.when(pl.col("fare_per_mile") > upper_fpm)
        .then(pl.lit("Tarif/Mil Ekstrem"))
        .when(pl.col("speed_mph") > upper_spd)
        .then(pl.lit("Kecepatan Ekstrem"))
        .when((pl.col("speed_mph") < 3.0) & (pl.col("duration_min") >= 30.0))
        .then(pl.lit("Kemacetan Ekstrem"))
        .when(pl.col("is_iforest_anomaly"))
        .then(pl.lit("Anomali Multivariat (IForest)"))
        .otherwise(pl.lit("Normal"))
        .alias("kategori_anomali")
    )

    # Simpan 2.500 baris anomali teratas + 2.500 baris normal untuk scatter/inspeksi di dashboard
    top_anom = df_scored.filter(pl.col("is_iforest_anomaly")).sort("anomaly_score", descending=True).head(2500)
    normal_samp = df_scored.filter(~pl.col("is_iforest_anomaly")).head(2500)
    pl.concat([top_anom, normal_samp]).write_parquet(processed_dir / "anomaly_samples.parquet")

    del X, df_sample, df_scored
    gc.collect()


def train_and_evaluate_models(con: duckdb.DuckDBPyConnection, processed_dir: Path) -> None:
    """Melatih model prediksi tarif dan durasi dengan Temporal Train/Test Split & Float32."""
    cleaned_path = (processed_dir / "trips_cleaned.parquet").as_posix()

    borough_map_sql = """
        CASE pu_borough
            WHEN 'Manhattan' THEN 1
            WHEN 'Queens' THEN 2
            WHEN 'Brooklyn' THEN 3
            WHEN 'Bronx' THEN 4
            WHEN 'Staten Island' THEN 5
            ELSE 6
        END
    """
    do_borough_map_sql = borough_map_sql.replace("pu_borough", "do_borough")

    base_select = f"""
        SELECT
            pu_borough AS wilayah,
            kategori_jarak,
            CAST(trip_distance AS FLOAT) AS trip_distance,
            CAST(jam AS FLOAT) AS jam,
            CAST(hari_idx AS FLOAT) AS hari_idx,
            CAST(is_weekend AS FLOAT) AS is_weekend,
            CAST(passenger_count AS FLOAT) AS passenger_count,
            CAST(pu_location_id AS FLOAT) AS pu_location_id,
            CAST(do_location_id AS FLOAT) AS do_location_id,
            CAST({borough_map_sql} AS FLOAT) AS pu_borough_id,
            CAST({do_borough_map_sql} AS FLOAT) AS do_borough_id,
            CAST((pu_location_id IN (132, 138, 1) OR do_location_id IN (132, 138, 1)) AS FLOAT) AS is_airport,
            CAST(fare_amount AS FLOAT) AS fare_amount,
            CAST(duration_min AS FLOAT) AS duration_min
        FROM read_parquet('{cleaned_path}')
    """

    df_train = con.sql(f"""
        {base_select}
        WHERE bulan IN ('{TRAIN_MONTHS[0]}', '{TRAIN_MONTHS[1]}')
        USING SAMPLE {TRAIN_SAMPLE_SIZE} ROWS (RESERVOIR, 42);
    """).pl()

    df_test = con.sql(f"""
        {base_select}
        WHERE bulan = '{TEST_MONTH}'
        USING SAMPLE {TEST_SAMPLE_SIZE} ROWS (RESERVOIR, 99);
    """).pl()

    feature_cols = [
        "trip_distance",
        "jam",
        "hari_idx",
        "is_weekend",
        "passenger_count",
        "pu_location_id",
        "do_location_id",
        "pu_borough_id",
        "do_borough_id",
        "is_airport",
    ]
    feature_labels = {
        "trip_distance": "Jarak Perjalanan (mil)",
        "jam": "Jam Keberangkatan",
        "hari_idx": "Hari dalam Minggu",
        "is_weekend": "Akhir Pekan",
        "passenger_count": "Jumlah Penumpang",
        "pu_location_id": "ID Zona Jemput",
        "do_location_id": "ID Zona Tujuan",
        "pu_borough_id": "Borough Jemput",
        "do_borough_id": "Borough Tujuan",
        "is_airport": "Rute Bandara (JFK/LGA/EWR)",
    }

    X_train = df_train.select(feature_cols).to_numpy().astype(np.float32)
    X_test = df_test.select(feature_cols).to_numpy().astype(np.float32)

    y_fare_train = df_train["fare_amount"].to_numpy().astype(np.float32)
    y_fare_test = df_test["fare_amount"].to_numpy().astype(np.float32)
    y_dur_train = df_train["duration_min"].to_numpy().astype(np.float32)
    y_dur_test = df_test["duration_min"].to_numpy().astype(np.float32)

    metrics_rows = []
    importance_rows = []

    # 1. Baseline Ridge Regression (Fare)
    t0 = time.perf_counter()
    ridge_fare = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    ridge_fare.fit(X_train, y_fare_train)
    pred_fare_ridge = ridge_fare.predict(X_test)
    metrics_rows.append({
        "target": "Tarif (USD)",
        "model": "Ridge Regression (Baseline)",
        "rmse": round(float(root_mean_squared_error(y_fare_test, pred_fare_ridge)), 3),
        "mae": round(float(mean_absolute_error(y_fare_test, pred_fare_ridge)), 3),
        "r2": round(float(r2_score(y_fare_test, pred_fare_ridge)), 4),
        "mape_pct": round(float(mean_absolute_percentage_error(y_fare_test, pred_fare_ridge) * 100.0), 2),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "train_seconds": round(time.perf_counter() - t0, 2),
    })

    # 2. HistGradientBoostingRegressor (Fare)
    t0 = time.perf_counter()
    hgb_fare = HistGradientBoostingRegressor(
        max_iter=150,
        max_depth=8,
        learning_rate=0.08,
        l2_regularization=1.0,
        categorical_features=[7, 8, 9],
        random_state=42,
    )
    hgb_fare.fit(X_train, y_fare_train)
    pred_fare_hgb = hgb_fare.predict(X_test)
    metrics_rows.append({
        "target": "Tarif (USD)",
        "model": "HistGradientBoostingRegressor",
        "rmse": round(float(root_mean_squared_error(y_fare_test, pred_fare_hgb)), 3),
        "mae": round(float(mean_absolute_error(y_fare_test, pred_fare_hgb)), 3),
        "r2": round(float(r2_score(y_fare_test, pred_fare_hgb)), 4),
        "mape_pct": round(float(mean_absolute_percentage_error(y_fare_test, pred_fare_hgb) * 100.0), 2),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "train_seconds": round(time.perf_counter() - t0, 2),
    })

    # Permutation importance pada subset uji 20.000 baris untuk efisiensi
    perm_fare = permutation_importance(
        hgb_fare, X_test[:20_000], y_fare_test[:20_000], n_repeats=5, random_state=42, n_jobs=-1
    )
    for idx, col in enumerate(feature_cols):
        importance_rows.append({
            "target": "Tarif (USD)",
            "fitur_kode": col,
            "fitur": feature_labels[col],
            "importance_mean": round(float(perm_fare.importances_mean[idx]), 4),
            "importance_std": round(float(perm_fare.importances_std[idx]), 4),
        })

    # 3. HistGradientBoostingRegressor (Durasi)
    t0 = time.perf_counter()
    hgb_dur = HistGradientBoostingRegressor(
        max_iter=150,
        max_depth=8,
        learning_rate=0.08,
        l2_regularization=1.0,
        categorical_features=[7, 8, 9],
        random_state=42,
    )
    hgb_dur.fit(X_train, y_dur_train)
    pred_dur_hgb = hgb_dur.predict(X_test)
    metrics_rows.append({
        "target": "Durasi (Menit)",
        "model": "HistGradientBoostingRegressor",
        "rmse": round(float(root_mean_squared_error(y_dur_test, pred_dur_hgb)), 3),
        "mae": round(float(mean_absolute_error(y_dur_test, pred_dur_hgb)), 3),
        "r2": round(float(r2_score(y_dur_test, pred_dur_hgb)), 4),
        "mape_pct": round(float(mean_absolute_percentage_error(y_dur_test, pred_dur_hgb) * 100.0), 2),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "train_seconds": round(time.perf_counter() - t0, 2),
    })

    perm_dur = permutation_importance(
        hgb_dur, X_test[:20_000], y_dur_test[:20_000], n_repeats=5, random_state=42, n_jobs=-1
    )
    for idx, col in enumerate(feature_cols):
        importance_rows.append({
            "target": "Durasi (Menit)",
            "fitur_kode": col,
            "fitur": feature_labels[col],
            "importance_mean": round(float(perm_dur.importances_mean[idx]), 4),
            "importance_std": round(float(perm_dur.importances_std[idx]), 4),
        })

    pl.DataFrame(metrics_rows).write_parquet(processed_dir / "model_metrics.parquet")
    pl.DataFrame(importance_rows).write_parquet(processed_dir / "model_feature_importance.parquet")

    # Simpan 5.000 baris prediksi sampel data uji (bulan Maret 2024)
    df_preds = df_test.head(5000).select(["wilayah", "kategori_jarak", "jam", "trip_distance"]).with_columns(
        [
            pl.Series("actual_fare", np.round(y_fare_test[:5000], 2)),
            pl.Series("predicted_fare", np.round(pred_fare_hgb[:5000], 2)),
            pl.Series("residual_fare", np.round(y_fare_test[:5000] - pred_fare_hgb[:5000], 2)),
            pl.Series("actual_duration", np.round(y_dur_test[:5000], 2)),
            pl.Series("predicted_duration", np.round(pred_dur_hgb[:5000], 2)),
            pl.Series("residual_duration", np.round(y_dur_test[:5000] - pred_dur_hgb[:5000], 2)),
        ]
    )
    df_preds.write_parquet(processed_dir / "model_predictions.parquet")

    del X_train, X_test, df_train, df_test
    gc.collect()


def run_pipeline(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    threads: int = 2,
    memory_limit: str = "4GB",
    skip_clean: bool = False,
) -> dict[str, int]:
    """Menjalankan keseluruhan pipeline end-to-end."""
    t_start = time.perf_counter()
    trip_files, lookup_file = validate_raw_inputs(raw_dir)
    trip_glob = (raw_dir / "yellow_tripdata_*.parquet").as_posix()
    print(f"[INFO] Ditemukan {len(trip_files)} file Parquet mentah.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        con = duckdb.connect()
        con.execute(f"SET threads = {int(threads)}")
        con.execute(f"SET memory_limit = '{memory_limit}'")
        con.execute(f"SET temp_directory = '{Path(tmp_dir).as_posix()}'")
        con.execute("SET preserve_insertion_order = false")

        cleaned_file = processed_dir / "trips_cleaned.parquet"
        if skip_clean and cleaned_file.exists():
            clean_count = con.execute(
                f"SELECT COUNT(*) FROM read_parquet('{cleaned_file.as_posix()}')"
            ).fetchone()[0]
            stats = {"raw_count": 0, "valid_time_count": 0, "valid_metrics_count": 0, "clean_count": int(clean_count)}
            print(f"[1/4] Dilewati (--skip-clean): memakai {cleaned_file.name} ({clean_count:,} baris)")
        else:
            print("[1/4] Membersihkan & menstandardisasi data skala besar di DuckDB ...")
            stats = build_clean_dataset(con, trip_glob, lookup_file, processed_dir)
            print(
                f"      Mentah: {stats['raw_count']:,} baris -> Bersih: {stats['clean_count']:,} baris"
            )

        print("[2/4] Menghasilkan tabel agregasi ringan (daily, hourly, routes) ...")
        build_aggregations(con, processed_dir)

        print("[3/4] Menjalankan deteksi anomali (IQR penuh + IsolationForest) ...")
        run_anomaly_detection(con, processed_dir)

        print("[4/4] Melatih & mengevaluasi model ML (Temporal Split Jan-Feb -> Mar) ...")
        train_and_evaluate_models(con, processed_dir)

        con.close()

    elapsed = time.perf_counter() - t_start
    print(f"[DONE] Pipeline selesai dalam {elapsed:.1f} detik. Output di {processed_dir}")
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pipeline data NYC Yellow Taxi Q1 2024.")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--processed-dir", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--memory-limit", type=str, default="4GB")
    parser.add_argument("--skip-clean", action="store_true")
    args = parser.parse_args(argv)
    try:
        run_pipeline(
            raw_dir=args.raw_dir,
            processed_dir=args.processed_dir,
            threads=args.threads,
            memory_limit=args.memory_limit,
            skip_clean=args.skip_clean,
        )
    except Exception as exc:
        print(f"[ERROR] Pipeline gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
