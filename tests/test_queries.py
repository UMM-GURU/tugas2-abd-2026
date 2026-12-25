"""Unit test untuk src/queries.py (tanggung jawab peran Data Backend).

Jalankan dari akar repo:
    python -m pytest -q

Menggunakan tabel kecil buatan sendiri di DuckDB in-memory agar CI GitHub Actions
berjalan cepat tanpa perlu mengunduh dataset dari HuggingFace Datasets.
"""

from datetime import date

import duckdb
import pytest

from src import queries as q


@pytest.fixture
def con():
    conn = duckdb.connect()
    conn.execute("""
        CREATE TABLE trips_daily_agg AS
        SELECT
            CAST(DATE '2024-01-01' + INTERVAL (range % 10) DAYS AS DATE) AS tanggal,
            CASE WHEN range % 2 = 0 THEN '2024-01' ELSE '2024-03' END AS bulan,
            CASE range % 3
                WHEN 0 THEN 'Manhattan'
                WHEN 1 THEN 'Queens'
                ELSE 'Brooklyn'
            END AS wilayah,
            CASE WHEN range % 2 = 0 THEN 'Kartu Kredit' ELSE 'Tunai' END AS payment_label,
            CASE WHEN range % 2 = 0 THEN 'Dekat (<2 mi)' ELSE 'Sedang (2-5 mi)' END AS kategori_jarak,
            10::BIGINT AS trip_count,
            150.0::DOUBLE AS sum_fare,
            25.0::DOUBLE AS sum_tip,
            180.0::DOUBLE AS sum_total,
            30.0::DOUBLE AS sum_distance,
            120.0::DOUBLE AS sum_duration,
            150.0::DOUBLE AS sum_speed,
            5.0::DOUBLE AS min_fare,
            45.0::DOUBLE AS max_fare,
            14.0::DOUBLE AS p50_fare,
            32.0::DOUBLE AS p95_fare
        FROM range(30);

        CREATE TABLE trips_hourly_agg AS
        SELECT
            '2024-01' AS bulan,
            CASE WHEN range % 2 = 0 THEN 'Manhattan' ELSE 'Queens' END AS wilayah,
            ((range % 7) + 1)::INTEGER AS hari_idx,
            'Senin' AS hari_nama,
            (range % 7 >= 5) AS is_weekend,
            (range % 24)::INTEGER AS jam,
            'Kartu Kredit' AS payment_label,
            20::BIGINT AS trip_count,
            300.0::DOUBLE AS sum_fare,
            45.0::DOUBLE AS sum_tip,
            360.0::DOUBLE AS sum_total,
            50.0::DOUBLE AS sum_distance,
            240.0::DOUBLE AS sum_duration,
            280.0::DOUBLE AS sum_speed
        FROM range(48);

        CREATE TABLE trips_route_top AS
        SELECT
            CASE WHEN range % 2 = 0 THEN 'Manhattan' ELSE 'Queens' END AS pu_borough,
            'Zona Asal ' || range AS pu_zone,
            'Manhattan' AS do_borough,
            'Zona Tujuan ' || range AS do_zone,
            (100 - range)::BIGINT AS trip_count,
            25.5::DOUBLE AS avg_fare,
            4.2::DOUBLE AS avg_distance,
            18.0::DOUBLE AS avg_duration,
            2550.0::DOUBLE AS total_revenue
        FROM range(20);

        CREATE TABLE anomaly_summary AS
        SELECT
            '2024-01' AS bulan,
            CASE WHEN range % 2 = 0 THEN 'Manhattan' ELSE 'Queens' END AS wilayah,
            (range % 24)::INTEGER AS jam,
            1000::BIGINT AS total_trips,
            15::BIGINT AS anom_tarif_tinggi,
            10::BIGINT AS anom_kecepatan_tinggi,
            5::BIGINT AS anom_macet_ekstrem,
            30::BIGINT AS total_anomali
        FROM range(10);

        CREATE TABLE anomaly_samples AS
        SELECT
            '2024-01' AS bulan,
            CASE WHEN range % 2 = 0 THEN 'Manhattan' ELSE 'Queens' END AS wilayah,
            'Midtown' AS pu_zone,
            'JFK Airport' AS do_zone,
            14::INTEGER AS jam,
            12.5::FLOAT AS trip_distance,
            45.0::FLOAT AS duration_min,
            70.0::FLOAT AS fare_amount,
            10.0::FLOAT AS tip_amount,
            16.7::FLOAT AS speed_mph,
            5.6::FLOAT AS fare_per_mile,
            (0.1 + range * 0.01)::FLOAT AS anomaly_score,
            (range % 2 = 0) AS is_iforest_anomaly,
            CASE WHEN range % 2 = 0 THEN 'Tarif/Mil Ekstrem' ELSE 'Normal' END AS kategori_anomali
        FROM range(20);

        CREATE TABLE model_metrics AS
        SELECT 'Tarif (USD)' AS target, 'HistGradientBoostingRegressor' AS model,
               3.12 AS rmse, 1.85 AS mae, 0.945 AS r2, 11.2 AS mape_pct,
               250000 AS train_rows, 100000 AS test_rows, 4.5 AS train_seconds
        UNION ALL
        SELECT 'Tarif (USD)', 'Ridge Regression (Baseline)',
               5.40, 3.10, 0.830, 19.8, 250000, 100000, 0.4;

        CREATE TABLE model_feature_importance AS
        SELECT 'Tarif (USD)' AS target, 'trip_distance' AS fitur_kode,
               'Jarak Perjalanan (mil)' AS fitur, 0.82 AS importance_mean, 0.01 AS importance_std
        UNION ALL
        SELECT 'Tarif (USD)', 'is_airport',
               'Rute Bandara (JFK/LGA/EWR)', 0.11, 0.005;

        CREATE TABLE model_predictions AS
        SELECT
            CASE WHEN range % 2 = 0 THEN 'Manhattan' ELSE 'Queens' END AS wilayah,
            'Sedang (2-5 mi)' AS kategori_jarak,
            10::INTEGER AS jam,
            3.5::FLOAT AS trip_distance,
            16.5::FLOAT AS actual_fare,
            15.9::FLOAT AS predicted_fare,
            0.6::FLOAT AS residual_fare,
            14.0::FLOAT AS actual_duration,
            13.5::FLOAT AS predicted_duration,
            0.5::FLOAT AS residual_duration
        FROM range(15);

        CREATE TABLE data_quality_stats AS
        SELECT 1 AS urutan, 'Data Mentah (Q1 2024)' AS tahap, 9000000 AS jumlah_baris, 100.0 AS persentase_tersisa
        UNION ALL
        SELECT 2, 'Bersih Final', 8100000, 90.0;
    """)
    return conn


def test_resolve_source_supports_hf_and_table():
    assert q.resolve_source("trips_daily_agg") == "trips_daily_agg"
    assert (
        q.resolve_source("trips_daily_agg", base_uri="hf://datasets/tim/nyc-taxi")
        == "read_parquet('hf://datasets/tim/nyc-taxi/trips_daily_agg.parquet')"
    )
    assert (
        q.resolve_source("hf://datasets/tim/nyc-taxi/custom.parquet")
        == "read_parquet('hf://datasets/tim/nyc-taxi/custom.parquet')"
    )


def test_get_filter_options(con):
    opts = q.get_filter_options(con)
    assert opts["min_date"] == date(2024, 1, 1)
    assert opts["max_date"] == date(2024, 1, 10)
    assert opts["wilayah"] == ["Brooklyn", "Manhattan", "Queens"]
    assert opts["payment_label"] == ["Kartu Kredit", "Tunai"]


def test_query_kpi_summary_with_and_without_filter(con):
    all_kpi = q.query_kpi_summary(con)
    assert all_kpi["total_trips"][0] == 300
    assert all_kpi["avg_fare"][0] == pytest.approx(15.0)

    filtered_kpi = q.query_kpi_summary(
        con,
        start_date="2024-01-01",
        end_date="2024-01-05",
        wilayah=["Manhattan"],
    )
    assert filtered_kpi["total_trips"][0] < 300
    assert filtered_kpi["total_trips"][0] > 0


def test_query_daily_trends_sorted_and_has_ma(con):
    df = q.query_daily_trends(con, ma_window=3)
    assert df.height == 10
    assert df["tanggal"].is_sorted()
    assert "ma_3d_trips" in df.columns
    assert "ma_3d_fare" in df.columns


def test_query_hourly_heatmap_and_borough_comparison(con):
    heatmap = q.query_hourly_heatmap(con, wilayah=["Manhattan"])
    assert heatmap.height > 0
    assert heatmap["trip_count"].sum() == 24 * 20

    comp = q.query_borough_comparison(con, payment_labels=["Kartu Kredit"])
    assert comp.height > 0
    assert set(comp["payment_label"].to_list()) == {"Kartu Kredit"}


def test_query_distance_fare_distribution_and_top_routes(con):
    dist = q.query_distance_fare_distribution(con, wilayah=["Manhattan", "Queens"])
    assert dist.height > 0
    assert {"min_fare", "p50_fare", "p95_fare", "max_fare"}.issubset(set(dist.columns))

    routes = q.query_top_routes(con, wilayah=["Manhattan"], limit=5)
    assert routes.height == 5
    assert routes["trip_count"].is_sorted(descending=True)


def test_query_anomalies(con):
    anom_sum = q.query_anomaly_summary(con)
    assert anom_sum.height == 2
    assert anom_sum["anomaly_rate_pct"][0] == pytest.approx(3.0)

    anom_samp = q.query_anomaly_samples(con, kategori_anomali=["Tarif/Mil Ekstrem"], limit=5)
    assert anom_samp.height == 5
    assert anom_samp["anomaly_score"].is_sorted(descending=True)


def test_query_ml_outputs_and_quality(con):
    metrics = q.query_model_metrics(con, target="Tarif (USD)")
    assert metrics.height == 2
    assert metrics["rmse"].is_sorted()

    fi = q.query_feature_importance(con, target="Tarif (USD)")
    assert fi.height == 2
    assert fi["importance_mean"].is_sorted(descending=True)

    preds = q.query_model_predictions(con, wilayah=["Manhattan"], limit=4)
    assert preds.height == 4

    quality = q.query_data_quality(con)
    assert quality.height == 2
    assert quality["urutan"].is_sorted()


def test_empty_filter_and_anomaly_filters(con):
    empty_kpi = q.query_kpi_summary(con, wilayah=["Unknown"])
    assert empty_kpi["total_trips"][0] == 0
    assert empty_kpi["avg_fare"][0] == 0.0

    empty_trends = q.query_daily_trends(con, wilayah=["Unknown"])
    assert empty_trends.is_empty()

    anom_filtered = q.query_anomaly_summary(con, bulan=["2024-01"], wilayah=["Manhattan"])
    assert anom_filtered.height == 1
    assert anom_filtered["wilayah"][0] == "Manhattan"

    routes_clamped = q.query_top_routes(con, limit=0)
    assert routes_clamped.height == 1
