"""Pipeline pemrosesan data skala besar (out-of-core) & analitik lanjutan.

Menjalankan:
    python scripts/build_dataset.py
"""

import json
import os
import urllib.request
import duckdb
import polars as pl

CSV_URL = "https://huggingface.co/datasets/iqballx/indonesian_news_datasets/resolve/main/data.csv"
RAW_CSV_PATH = "data/data.csv"
CLEAN_PARQUET_PATH = "data/indonesian_news_clean.parquet"
METRICS_JSON_PATH = "docs/model_metrics.json"


def unduh_dataset_jika_belum_ada() -> None:
    os.makedirs("data", exist_ok=True)
    if os.path.exists(RAW_CSV_PATH):
        ukuran_mb = os.path.getsize(RAW_CSV_PATH) / (1024 * 1024)
        print(f"[INFO] File {RAW_CSV_PATH} sudah tersedia ({ukuran_mb:.1f} MB).")
        return

    print(f"[INFO] Mengunduh dataset mentah dari {CSV_URL} ...")
    urllib.request.urlretrieve(CSV_URL, RAW_CSV_PATH)
    ukuran_mb = os.path.getsize(RAW_CSV_PATH) / (1024 * 1024)
    print(f"[OK] Unduhan selesai ({ukuran_mb:.1f} MB).")


def bangun_parquet_dan_analitik() -> None:
    con = duckdb.connect()

    print("[INFO] Memproses pembersihan & ekstraksi fitur out-of-core via DuckDB...")
    con.execute(f"""
        COPY (
            WITH raw_clean AS (
                SELECT
                    TRY_CAST(id AS BIGINT) AS id,
                    LOWER(TRIM(COALESCE(source, 'tidak_diketahui'))) AS source,
                    TRIM(title) AS title,
                    TRIM(url) AS url,
                    COALESCE(
                        NULLIF(LOWER(regexp_extract(url, 'https?://([^./]+)\.', 1)), ''),
                        'umum'
                    ) AS kanal,
                    TRIM(COALESCE(content, '')) AS content,
                    TRIM(COALESCE(summary, '')) AS summary,
                    TRY_CAST(date AS TIMESTAMP) AS date,
                    TRY_CAST(created_at AS TIMESTAMP) AS created_at,
                    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at,
                    array_length(string_split(TRIM(COALESCE(content, '')), ' ')) AS jumlah_kata,
                    ROW_NUMBER() OVER (
                        PARTITION BY COALESCE(NULLIF(TRIM(url), ''), TRIM(title))
                        ORDER BY TRY_CAST(date AS TIMESTAMP) DESC NULLS LAST
                    ) AS rn
                FROM read_csv_auto('{RAW_CSV_PATH}', ignore_errors=true)
                WHERE title IS NOT NULL
                  AND TRIM(title) <> ''
                  AND TRY_CAST(date AS TIMESTAMP) IS NOT NULL
            )
            SELECT
                id,
                source,
                title,
                url,
                CASE
                    WHEN kanal IN ('www', 'm', 'amp') THEN 'umum'
                    ELSE kanal
                END AS kanal,
                summary,
                date,
                CAST(date AS DATE) AS tanggal,
                EXTRACT(HOUR FROM date)::INTEGER AS jam_publikasi,
                created_at,
                updated_at,
                jumlah_kata,
                CASE
                    WHEN jumlah_kata < 150 THEN 'Berita Singkat (<150 kata)'
                    WHEN jumlah_kata <= 400 THEN 'Berita Standar (150-400 kata)'
                    ELSE 'Artikel Mendalam (>400 kata)'
                END AS kategori_panjang
            FROM raw_clean
            WHERE rn = 1
              AND date >= TIMESTAMP '2000-01-01 00:00:00'
              AND date <= TIMESTAMP '2026-12-31 23:59:59'
        ) TO '{CLEAN_PARQUET_PATH}' (FORMAT PARQUET, COMPRESSION ZSTD);
    """)

    ukuran_parquet = os.path.getsize(CLEAN_PARQUET_PATH) / (1024 * 1024)
    total_baris = con.execute(f"SELECT COUNT(*) FROM read_parquet('{CLEAN_PARQUET_PATH}')").fetchone()[0]
    print(f"[OK] Parquet tersimpan di {CLEAN_PARQUET_PATH} ({ukuran_parquet:.2f} MB, {total_baris:,} baris bersih).")

    # Analitik Lanjutan: Deteksi Anomali Lonjakan Volume Berita Harian (Rolling Z-Score + Evaluasi)
    df_harian = con.sql(f"""
        SELECT
            tanggal,
            COUNT(*) AS volume_berita,
            ROUND(AVG(jumlah_kata), 2) AS rata_kata
        FROM read_parquet('{CLEAN_PARQUET_PATH}')
        GROUP BY tanggal
        ORDER BY tanggal ASC
    """).pl()

    df_eval = (
        df_harian.with_columns([
            pl.col("volume_berita").rolling_mean(window_size=14, min_periods=3).alias("roll_mean"),
            pl.col("volume_berita").rolling_std(window_size=14, min_periods=3).alias("roll_std"),
        ])
        .with_columns(
            ((pl.col("volume_berita") - pl.col("roll_mean")) / (pl.col("roll_std") + 1e-6)).alias("z_score")
        )
        .with_columns(
            (pl.col("z_score") > 2.0).fill_null(False).alias("pred_anomali")
        )
    )

    # Ground-truth proxy: persentil ke-95 volume harian (lonjakan peristiwa ekstrem)
    ambang_p95 = float(df_eval["volume_berita"].quantile(0.95))
    df_eval = df_eval.with_columns(
        (pl.col("volume_berita") >= ambang_p95).alias("actual_spike")
    )

    tp = int(df_eval.filter(pl.col("pred_anomali") & pl.col("actual_spike")).height)
    fp = int(df_eval.filter(pl.col("pred_anomali") & ~pl.col("actual_spike")).height)
    fn = int(df_eval.filter(~pl.col("pred_anomali") & pl.col("actual_spike")).height)

    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) > 0 else 0.0

    os.makedirs("docs", exist_ok=True)
    metrik = {
        "model": "Rolling 14-Day Z-Score Spike Detector (threshold z > 2.0)",
        "total_baris_bersih": int(total_baris),
        "ukuran_parquet_mb": round(ukuran_parquet, 2),
        "ambang_p95_harian": round(ambang_p95, 2),
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
    }
    with open(METRICS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(metrik, f, indent=2)

    print(f"[OK] Evaluasi model anomali tersimpan di {METRICS_JSON_PATH} (F1-Score: {f1}).")


if __name__ == "__main__":
    unduh_dataset_jika_belum_ada()
    bangun_parquet_dan_analitik()