"""Analitik lanjutan di atas deret waktu pemberitaan.

Dua analitik, keduanya memakai data latih/uji dan metrik evaluasi:

1. Peramalan volume harian (regresi fitur lag + rata-rata bergerak).
   Split kronologis 80/20, metrik RMSE, MAE, sMAPE.
2. Deteksi anomali volume harian (Isolation Forest), diuji terhadap label
   pembanding z-score robust (|z| >= ambang adaptif), metrik precision, recall, F1.

Seluruh agregasi berat dijalankan DuckDB secara berparameter (?); Python hanya
menerima deret harian ringkas sehingga hemat memori.
"""
from __future__ import annotations

from typing import Sequence

import duckdb
import numpy as np
import polars as pl

from src.queries import _execute_to_polars

AMBANG_Z = 3.0          # label pembanding anomali
FRAKSI_UJI = 0.2        # 20% terakhir deret dipakai sebagai data uji
KONTAMINASI = 0.02      # perkiraan proporsi anomali untuk Isolation Forest


def deret_harian(
    con: duckdb.DuckDBPyConnection,
    where: str,
    params: Sequence | None = None,
) -> pl.DataFrame:
    """Ambil deret volume harian blok terpadat dari tabel `berita`.

    Args:
        con: Koneksi DuckDB aktif (tabel `berita` sudah tersedia).
        where: Klausa WHERE hasil `src.queries.bangun_filter_sql`.
        params: Daftar parameter terikat (`?`) untuk klausa WHERE.

    Returns:
        Polars DataFrame kolom `tanggal` dan `volume`, terurut naik.
    """
    sql = f"""
        SELECT tanggal, count(*) AS volume
        FROM berita
        WHERE {where}
        GROUP BY tanggal
        ORDER BY tanggal ASC
    """
    mentah = _execute_to_polars(con, sql, params)
    if mentah.is_empty():
        return mentah

    # Dataset hanya memuat hari yang punya berita dan kepadatan scrape tidak
    # merata (blok padat Okt 2025 - Jan 2026). Seleksi rentang bulan terpadat
    # berurutan (median volume harian >= 10% bulan terpadat) agar model tidak
    # dilatih di atas deret yang banyak bolongnya.
    bulan = mentah.group_by(pl.col("tanggal").dt.truncate("1mo").alias("bln")).agg(
        pl.len().alias("n_hari"), pl.col("volume").median().alias("median_hari")
    ).sort("bln").with_columns(
        (pl.col("median_hari") >= pl.col("median_hari").max() * 0.1).alias("padat")
    ).with_columns(pl.col("padat").rle_id().alias("grup")).filter(pl.col("padat"))
    if bulan.is_empty():
        return mentah
    terpanjang = bulan.group_by("grup").len().sort("len", descending=True)["grup"][0]
    awal, akhir = (
        bulan.filter(pl.col("grup") == terpanjang).select(
            pl.col("bln").min().alias("awal"),
            pl.col("bln").max().dt.offset_by("1mo").alias("akhir"),
        ).row(0)
    )
    blok = mentah.filter(pl.col("tanggal").is_between(awal, akhir, closed="left"))
    # Buang hari bolong di dalam blok (scrape gagal): < 10% median blok.
    return blok.filter(pl.col("volume") >= blok["volume"].median() * 0.1)


def _fitur(volume: np.ndarray) -> np.ndarray:
    """Susun matriks fitur lag (lag-1, lag-7, rata-rata 7 hari sebelumnya)."""
    n = len(volume)
    baris = []
    for i in range(n):
        if i < 7:
            continue
        baris.append([volume[i - 1], volume[i - 7], volume[i - 7:i].mean()])
    return np.asarray(baris, dtype=float)


def latih_peramalan(deret: pl.DataFrame) -> dict:
    """Latih model peramalan volume harian dan evaluasi pada data uji (80/20).

    Args:
        deret: DataFrame hasil `deret_harian`.

    Returns:
        Dict berisi `metrik` (rmse, mae, smape, n_latih, n_uji), `uji`
        (DataFrame tanggal/aktual/prediksi), dan `ramalan` (7 hari ke depan).
        Bila data kurang dari 30 hari, `metrik` bernilai None.
    """
    from sklearn.linear_model import LinearRegression

    volume = deret["volume"].to_numpy().astype(float)
    tanggal = deret["tanggal"].to_list()
    if len(volume) < 30:
        return {"metrik": None, "uji": pl.DataFrame(), "ramalan": pl.DataFrame()}

    x = _fitur(volume)
    y = volume[7:]
    tgl_fitur = tanggal[7:]
    potong = int(len(y) * (1 - FRAKSI_UJI))

    model = LinearRegression().fit(x[:potong], y[:potong])
    pred = model.predict(x[potong:])
    aktual = y[potong:]
    galat = np.abs(aktual - pred)
    # sMAPE dipakai agar aman terhadap nilai rendah/nol.
    smape = np.mean(2 * galat / np.maximum(np.abs(aktual) + np.abs(pred), 1)) * 100
    metrik = {
        "rmse": float(np.sqrt(np.mean((aktual - pred) ** 2))),
        "mae": float(galat.mean()),
        "smape": float(smape),
        "n_latih": int(potong),
        "n_uji": int(len(y) - potong),
    }
    uji = pl.DataFrame({"tanggal": tgl_fitur[potong:], "aktual": aktual, "prediksi": pred})

    # Ramalan 7 hari memakai baseline musiman (rata-rata 7 hari terakhir) agar
    # tidak mengalami ledakan ekstrapolasi rekursif saat tren sedang menanjak.
    baseline = float(np.mean(volume[-7:]))
    ramalan_df = pl.DataFrame({"langkah_hari": list(range(1, 8)), "ramalan": [baseline] * 7})
    return {"metrik": metrik, "uji": uji, "ramalan": ramalan_df}


def deteksi_anomali(deret: pl.DataFrame) -> dict:
    """Deteksi hari dengan volume tidak wajar memakai Isolation Forest.

    Label pembanding dibuat dari z-score robust (berbasis median-7 dan MAD)
    agar metrik Precision/Recall/F1 tetap dapat dihitung tanpa anotasi manual.

    Args:
        deret: DataFrame hasil `deret_harian`.

    Returns:
        Dict berisi `metrik` (precision, recall, f1, n_anomali, n_label) dan
        `tabel` (DataFrame tanggal, volume, z_score, anomali).
    """
    from sklearn.ensemble import IsolationForest

    volume = deret["volume"].to_numpy().astype(float)
    if len(volume) < 30:
        return {"metrik": None, "tabel": pl.DataFrame()}

    dasar = np.array([
        np.median(volume[max(0, i - 7):i]) if i else np.median(volume[:7])
        for i in range(len(volume))
    ])
    mad = np.median(np.abs(volume - dasar)) or 1.0
    z = (volume - dasar) / mad
    ambang = min(AMBANG_Z, float(np.quantile(np.abs(z), 1 - KONTAMINASI)))
    label = np.abs(z) >= ambang

    fitur = np.column_stack([volume, z])
    model = IsolationForest(contamination=KONTAMINASI, random_state=42, n_estimators=200)
    tebak = model.fit_predict(fitur) == -1

    tp = int(np.sum(tebak & label))
    precision = tp / max(int(tebak.sum()), 1)
    recall = tp / max(int(label.sum()), 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    metrik = {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "n_anomali": int(tebak.sum()),
        "n_label": int(label.sum()),
    }
    tabel = pl.DataFrame({
        "tanggal": deret["tanggal"].to_list(),
        "volume": volume,
        "z_score": z,
        "anomali": tebak,
    })
    return {"metrik": metrik, "tabel": tabel}
