import numpy as np
import polars as pl
import pytest

from src.anomaly_model import (
    evaluate_anomaly_model,
    prepare_features,
)


def create_population_data(rows=100):
    rng = np.random.default_rng(42)

    return pl.DataFrame({
        "population_sum": rng.uniform(100, 10000, rows),
        "population_mean": rng.uniform(0.1, 10, rows),
        "pixel_count": rng.integers(100, 10000, rows),
    })


def test_prepare_features_returns_log_transformed_array():
    data = create_population_data()

    features = prepare_features(data)

    assert features.shape == (100, 3)
    assert np.isfinite(features).all()
    assert (features >= 0).all()


def test_evaluate_anomaly_model_returns_valid_metrics():
    result = evaluate_anomaly_model(create_population_data())

    for metric in ("precision", "recall", "f1", "roc_auc"):
        assert 0 <= result[metric] <= 1

    assert result["train_rows"] == 80
    assert result["clean_test_rows"] == 20
    assert result["synthetic_anomaly_rows"] == 2
    assert result["evaluation_rows"] == 22


def test_evaluate_anomaly_model_is_reproducible():
    data = create_population_data()

    first = evaluate_anomaly_model(data)
    second = evaluate_anomaly_model(data)

    assert first["f1"] == second["f1"]
    assert first["roc_auc"] == second["roc_auc"]
    assert first["confusion_matrix"] == second["confusion_matrix"]


def test_prepare_features_rejects_missing_columns():
    data = pl.DataFrame({
        "population_sum": [100.0] * 20,
        "population_mean": [1.0] * 20,
    })

    with pytest.raises(ValueError, match="Kolom wajib"):
        prepare_features(data)


def test_prepare_features_rejects_null_values():
    data = create_population_data()
    data = data.with_columns(
        pl.when(pl.int_range(pl.len()) == 0)
        .then(None)
        .otherwise(pl.col("population_sum"))
        .alias("population_sum")
    )

    with pytest.raises(ValueError, match="NULL"):
        prepare_features(data)


def test_evaluate_anomaly_model_rejects_invalid_contamination():
    with pytest.raises(ValueError, match="contamination"):
        evaluate_anomaly_model(
            create_population_data(),
            contamination=0.8,
        )


def test_prepare_features_rejects_too_few_rows():
    with pytest.raises(ValueError, match="Minimal diperlukan 20"):
        prepare_features(create_population_data(rows=10))
