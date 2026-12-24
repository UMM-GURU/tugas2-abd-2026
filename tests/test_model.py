import json

import polars as pl

from src.model import latih_dan_evaluasi, siapkan_dataset_model


def test_model_split_berbasis_waktu_tanpa_kebocoran(tmp_path):
    agregat_dir = tmp_path / "agregat"
    agregat_dir.mkdir(parents=True, exist_ok=True)

    prov_rows = []
    iklim_rows = []
    for yr in range(2016, 2026):
        for bln in range(1, 13):
            oni = 1.2 if yr in (2019, 2023) else -0.5
            dmi = 0.8 if yr in (2019, 2023) else -0.2
            iklim_rows.append({"tahun": yr, "bulan": bln, "oni": oni, "dmi": dmi})
            for prov, pulau in [("Jawa Barat", "Jawa"), ("Maluku", "Maluku")]:
                pct = 65.0 if (yr in (2019, 2023) and bln in (8, 9, 10)) else (
                    125.0 if bln in (1, 2) else 100.0
                )
                prov_rows.append(
                    {
                        "tahun": yr,
                        "bulan": bln,
                        "provinsi": prov,
                        "pulau": pulau,
                        "pct_normal": pct,
                    }
                )

    prov_path = agregat_dir / "bulanan_prov.parquet"
    iklim_path = agregat_dir / "indeks_iklim.parquet"
    pl.DataFrame(prov_rows).write_parquet(prov_path)
    pl.DataFrame(iklim_rows).write_parquet(iklim_path)

    df_model = siapkan_dataset_model(prov_path, iklim_path)
    df_pred, df_metrik = latih_dan_evaluasi(
        df_model,
        agregat_dir=agregat_dir,
        tahun_batas_latih=2022,
        simpan_model=False,
    )

    assert df_pred["target_tahun"].min() >= 2023
    assert df_pred["target_tahun"].max() <= 2025

    assert set(df_metrik["model"].to_list()) == {
        "HistGradientBoosting",
        "Baseline Persistence",
    }
    for cm_str in df_metrik["cm_json"].to_list():
        cm = json.loads(cm_str)
        assert len(cm) == 3 and len(cm[0]) == 3

    n_latih = df_metrik["n_latih"][0]
    n_uji = df_metrik["n_uji"][0]
    assert n_latih > 0 and n_uji == df_pred.height

