import argparse
import json
import os
from pathlib import Path

import joblib
import polars as pl
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

KATEGORI_HUJAN = ["Bawah Normal", "Normal", "Atas Normal"]


def klasifikasi_pct_normal(pct: pl.Expr) -> pl.Expr:
    return (
        pl.when(pct < 85.0)
        .then(pl.lit("Bawah Normal"))
        .when(pct <= 115.0)
        .then(pl.lit("Normal"))
        .otherwise(pl.lit("Atas Normal"))
    )


def siapkan_dataset_model(
    bulanan_prov_path: Path,
    indeks_iklim_path: Path,
) -> pl.DataFrame:
    df_prov = pl.read_parquet(bulanan_prov_path)
    df_iklim = pl.read_parquet(indeks_iklim_path)

    df = (
        df_prov.join(
            df_iklim.select(["tahun", "bulan", "oni", "dmi"]),
            on=["tahun", "bulan"],
            how="left",
        )
        .sort(["provinsi", "tahun", "bulan"])
        .with_columns(
            klasifikasi_pct_normal(pl.col("pct_normal")).alias("kategori_ini")
        )
        .with_columns(
            pl.col("pct_normal").shift(1).over("provinsi").alias("pct_lag1"),
            pl.col("pct_normal").shift(2).over("provinsi").alias("pct_lag2"),
            pl.col("oni").shift(1).over("provinsi").alias("oni_lag1"),
            pl.col("oni").shift(2).over("provinsi").alias("oni_lag2"),
            pl.col("oni").shift(3).over("provinsi").alias("oni_lag3"),
            pl.col("dmi").shift(1).over("provinsi").alias("dmi_lag1"),
            pl.col("dmi").shift(2).over("provinsi").alias("dmi_lag2"),
            pl.col("dmi").shift(3).over("provinsi").alias("dmi_lag3"),
            pl.col("kategori_ini").shift(-1).over("provinsi").alias("kategori_aktual"),
            pl.col("tahun").shift(-1).over("provinsi").alias("target_tahun"),
            pl.col("bulan").shift(-1).over("provinsi").alias("target_bulan"),
        )
        .drop_nulls(
            subset=[
                "pct_lag1",
                "pct_lag2",
                "oni_lag3",
                "dmi_lag3",
                "kategori_aktual",
                "target_tahun",
            ]
        )
    )
    return df


def latih_dan_evaluasi(
    df: pl.DataFrame,
    agregat_dir: Path,
    tahun_batas_latih: int = 2022,
    simpan_model: bool = True,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    fitur_numerik = [
        "pct_normal",
        "pct_lag1",
        "pct_lag2",
        "oni",
        "oni_lag1",
        "oni_lag2",
        "oni_lag3",
        "dmi",
        "dmi_lag1",
        "dmi_lag2",
        "dmi_lag3",
        "bulan",
    ]
    fitur_kategorik = ["pulau"]
    semua_fitur = fitur_numerik + fitur_kategorik

    df_latih = df.filter(pl.col("target_tahun") <= tahun_batas_latih)
    df_uji = df.filter(pl.col("target_tahun") > tahun_batas_latih)

    if df_latih.height == 0 or df_uji.height == 0:
        raise ValueError(
            f"Data latih ({df_latih.height}) atau uji ({df_uji.height}) kosong."
        )

    X_latih = df_latih.select(semua_fitur).to_pandas()
    y_latih = df_latih["kategori_aktual"].to_list()
    X_uji = df_uji.select(semua_fitur).to_pandas()
    y_uji = df_uji["kategori_aktual"].to_list()
    y_baseline = df_uji["kategori_ini"].to_list()

    pre = ColumnTransformer(
        transformers=[
            (
                "kat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                fitur_kategorik,
            ),
            ("num", "passthrough", fitur_numerik),
        ]
    )
    clf = Pipeline(
        steps=[
            ("pre", pre),
            (
                "model",
                HistGradientBoostingClassifier(
                    max_iter=200,
                    learning_rate=0.05,
                    random_state=42,
                ),
            ),
        ]
    )
    clf.fit(X_latih, y_latih)
    y_pred = clf.predict(X_uji).tolist()

    df_prediksi = df_uji.select(
        ["tahun", "bulan", "target_tahun", "target_bulan", "provinsi", "pulau", "kategori_aktual"]
    ).with_columns(
        pl.Series("prediksi_model", y_pred),
        pl.Series("prediksi_baseline", y_baseline),
    )

    metrik_rows = []
    for nama, pred in [
        ("HistGradientBoosting", y_pred),
        ("Baseline Persistence", y_baseline),
    ]:
        f1 = float(f1_score(y_uji, pred, average="macro", zero_division=0))
        acc = float(accuracy_score(y_uji, pred))
        cm = confusion_matrix(y_uji, pred, labels=KATEGORI_HUJAN).tolist()
        metrik_rows.append(
            {
                "model": nama,
                "macro_f1": round(f1, 4),
                "akurasi": round(acc, 4),
                "cm_json": json.dumps(cm),
                "n_latih": int(df_latih.height),
                "n_uji": int(df_uji.height),
            }
        )
    df_metrik = pl.DataFrame(metrik_rows)

    agregat_dir.mkdir(parents=True, exist_ok=True)
    for df_out, nama_file in [
        (df_prediksi, "prediksi_bulanan.parquet"),
        (df_metrik, "metrik_model.parquet"),
    ]:
        target = agregat_dir / nama_file
        tmp = target.with_suffix(".parquet.tmp")
        df_out.write_parquet(tmp)
        os.replace(tmp, target)

    if simpan_model:
        model_dir = agregat_dir.parent / "processed"
        model_dir.mkdir(parents=True, exist_ok=True)
        model_path = model_dir / "model_hujan.joblib"
        tmp_model = model_dir / "model_hujan.joblib.tmp"
        joblib.dump(clf, tmp_model)
        os.replace(tmp_model, model_path)

    return df_prediksi, df_metrik


def main() -> int:
    parser = argparse.ArgumentParser(description="Latih model prakiraan sifat hujan")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(os.environ.get("PIPELINE_DATA_DIR", "data")),
    )
    args = parser.parse_args()

    agregat_dir = args.data_dir / "agregat"
    df = siapkan_dataset_model(
        agregat_dir / "bulanan_prov.parquet",
        agregat_dir / "indeks_iklim.parquet",
    )
    _, df_metrik = latih_dan_evaluasi(df, agregat_dir)
    print(df_metrik.select(["model", "macro_f1", "akurasi", "n_latih", "n_uji"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
