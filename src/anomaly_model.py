"""Evaluasi deteksi anomali populasi menggunakan Isolation Forest."""

from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = PROJECT_ROOT / "data" / "processed" / "population_grid.parquet"

REQUIRED_COLUMNS = [
    "population_sum",
    "population_mean",
    "pixel_count",
]

FEATURE_NAMES = [
    "log_population_sum",
    "log_population_mean",
    "log_pixel_count",
]


def load_population_data(path=DATA_FILE):
    """Membaca hanya kolom yang diperlukan dari Parquet."""
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"File Parquet tidak ditemukan: {path}")

    return pl.read_parquet(path, columns=REQUIRED_COLUMNS)


def prepare_features(data):
    """Validasi data dan membentuk fitur log untuk mengurangi skewness."""
    if not isinstance(data, pl.DataFrame):
        raise TypeError("data harus berupa polars.DataFrame.")

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(f"Kolom wajib tidak tersedia: {missing}")

    if data.height < 20:
        raise ValueError("Minimal diperlukan 20 baris untuk train/test split.")

    selected = data.select(REQUIRED_COLUMNS)

    if any(selected[column].null_count() for column in REQUIRED_COLUMNS):
        raise ValueError("Data fitur tidak boleh mengandung nilai NULL.")

    values = selected.to_numpy().astype(np.float64, copy=False)

    if not np.isfinite(values).all():
        raise ValueError("Data fitur harus berupa nilai finite.")

    if (values < 0).any():
        raise ValueError("Fitur populasi dan pixel_count tidak boleh negatif.")

    return np.log1p(values)


def evaluate_anomaly_model(
    data,
    test_size=0.2,
    anomaly_fraction=0.1,
    anomaly_multiplier=20.0,
    contamination=0.05,
    random_state=42,
):
    """Latih Isolation Forest dan evaluasi menggunakan anomali simulasi."""

    if not 0 < test_size < 1:
        raise ValueError("test_size harus berada di antara 0 dan 1.")

    if not 0 < anomaly_fraction < 1:
        raise ValueError("anomaly_fraction harus berada di antara 0 dan 1.")

    if anomaly_multiplier <= 1:
        raise ValueError("anomaly_multiplier harus lebih besar dari 1.")

    if not 0 < contamination <= 0.5:
        raise ValueError("contamination harus berada pada rentang (0, 0.5].")

    features = prepare_features(data)

    train_features, clean_test_features = train_test_split(
        features,
        test_size=test_size,
        random_state=random_state,
        shuffle=True,
    )

    anomaly_count = max(
        1,
        round(len(clean_test_features) * anomaly_fraction),
    )

    # Buat anomali hanya pada salinan data uji.
    anomaly_features = clean_test_features[:anomaly_count].copy()

    # Simulasikan lonjakan populasi sebesar anomaly_multiplier kali.
    for column_index in (0, 1):
        original_values = np.expm1(anomaly_features[:, column_index])
        anomaly_features[:, column_index] = np.log1p(
            original_values * anomaly_multiplier
        )

    rng = np.random.default_rng(random_state)
    rng.shuffle(anomaly_features, axis=0)

    evaluation_features = np.vstack(
        (clean_test_features, anomaly_features)
    )

    labels = np.concatenate(
        (
            np.zeros(len(clean_test_features), dtype=np.int8),
            np.ones(anomaly_count, dtype=np.int8),
        )
    )

    # Model hanya dilatih menggunakan data latih normal.
    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )

    model.fit(train_features)

    predictions = (
        model.predict(evaluation_features) == -1
    ).astype(np.int8)

    anomaly_scores = -model.decision_function(evaluation_features)

    matrix = confusion_matrix(labels, predictions, labels=[0, 1])

    return {
        "train_rows": len(train_features),
        "clean_test_rows": len(clean_test_features),
        "synthetic_anomaly_rows": int(anomaly_count),
        "evaluation_rows": len(evaluation_features),
        "features": FEATURE_NAMES,
        "anomaly_multiplier": float(anomaly_multiplier),
        "contamination": float(contamination),
        "precision": float(
            precision_score(labels, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(labels, predictions, zero_division=0)
        ),
        "f1": float(
            f1_score(labels, predictions, zero_division=0)
        ),
        "roc_auc": float(
            roc_auc_score(labels, anomaly_scores)
        ),
        "confusion_matrix": matrix.tolist(),
    }


def main():
    """Jalankan evaluasi dan tampilkan metrik."""
    data = load_population_data()
    results = evaluate_anomaly_model(data)

    print("=== EVALUASI ISOLATION FOREST ===")
    print("Catatan: label anomali pada evaluasi ini merupakan simulasi.")

    for key, value in results.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
