"""Halaman 3: Deteksi anomali IQR/IsolationForest dan evaluasi model regresi."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import streamlit as st

from pages import ui_core as ui

ui.render_page_header("Anomali & Model ML", "shield-alert", "Audit Anomali & Uji Temporal Maret 2024")
con, _, filters = ui.get_active_context()

if not ui.has_valid_selections(filters):
    ui.render_empty_state()
    st.stop()

all_samples = ui.fetch_anomaly_samples(con, wilayah=filters["wilayah"], limit=2000)
anom_cats = sorted(all_samples["kategori_anomali"].unique().to_list()) if not all_samples.is_empty() else []
selected_cats = (
    st.multiselect("Kategori Sampel IsolationForest", options=anom_cats, default=anom_cats, key="ctrl_anom_cats")
    if anom_cats
    else []
)

top_left, top_right = st.columns([1.0, 1.35], gap="large")

with top_left:
    anom_view = (
        st.segmented_control(
            "Anomali Wilayah",
            options=["Persentase (%)", "Komposisi"],
            default="Persentase (%)",
            key="ctrl_anom_view",
        )
        or "Persentase (%)"
    )
    if not filters["bulan"]:
        ui.render_empty_state(["Tidak ada bulan yang cocok dengan rentang tanggal terpilih."])
    else:
        df_anom = ui.fetch_anomaly_summary(con, bulan=filters["bulan"], wilayah=filters["wilayah"])
        if df_anom.is_empty():
            ui.render_empty_state()
        else:
            df_anom_pd = df_anom.with_columns(
                [
                    pl.col("total_trips").cast(pl.Int64),
                    pl.col("anom_tarif_tinggi").cast(pl.Int64),
                    pl.col("anom_kecepatan_tinggi").cast(pl.Int64),
                    pl.col("anom_macet_ekstrem").cast(pl.Int64),
                    pl.col("total_anomali").cast(pl.Int64),
                    pl.col("anomaly_rate_pct").cast(pl.Float64),
                ]
            ).to_pandas()

            if anom_view == "Persentase (%)":
                fig_anom = px.bar(
                    df_anom_pd,
                    x="wilayah",
                    y="anomaly_rate_pct",
                    color="anomaly_rate_pct",
                    color_continuous_scale=ui.COLOR_SCALE_SOFT,
                    hover_data=["total_trips", "total_anomali", "anom_tarif_tinggi", "anom_kecepatan_tinggi"],
                    labels={"wilayah": "Borough", "anomaly_rate_pct": "Anomali (%)"},
                )
                ui.apply_editorial_chart(fig_anom, "Tingkat Anomali per Borough", "Borough", "Anomali (%)", height=390)
                fig_anom.update_coloraxes(colorbar={"thickness": 9})
            else:
                fig_anom = go.Figure()
                for col_name, label, color in [
                    ("anom_tarif_tinggi", "Tarif/Mil Tinggi", ui.COLOR_CORAL),
                    ("anom_kecepatan_tinggi", "Kecepatan Tinggi", ui.COLOR_ACCENT),
                    ("anom_macet_ekstrem", "Macet Ekstrem", ui.COLOR_PRIMARY),
                ]:
                    fig_anom.add_trace(
                        go.Bar(x=df_anom_pd["wilayah"], y=df_anom_pd[col_name], name=label, marker_color=color)
                    )
                fig_anom.update_layout(barmode="stack")
                ui.apply_editorial_chart(fig_anom, "Komposisi Anomali per Borough", "Borough", "Trip", height=390)
            st.plotly_chart(fig_anom, width="stretch")

with top_right:
    scatter_mode = (
        st.segmented_control(
            "Sumbu Sebaran",
            options=["Jarak vs Tarif", "Kecepatan vs Tarif/Mil"],
            default="Jarak vs Tarif",
            key="ctrl_scatter_mode",
        )
        or "Jarak vs Tarif"
    )
    if all_samples.is_empty():
        ui.render_empty_state()
    elif not selected_cats:
        ui.render_empty_state(["Pilih minimal satu kategori anomali pada filter di atas."])
    else:
        df_samp = all_samples.filter(pl.col("kategori_anomali").is_in(selected_cats))
        if df_samp.is_empty():
            ui.render_empty_state()
        else:
            if scatter_mode == "Jarak vs Tarif":
                x_col, y_col, x_lbl, y_lbl = "trip_distance", "fare_amount", "Jarak (mil)", "Tarif (USD)"
            else:
                x_col, y_col, x_lbl, y_lbl = "speed_mph", "fare_per_mile", "Kecepatan (mph)", "Tarif/Mil (USD)"

            fig_scatter = px.scatter(
                df_samp.to_pandas(),
                x=x_col,
                y=y_col,
                color="kategori_anomali",
                color_discrete_sequence=ui.PALETTE_DISCRETE,
                opacity=0.7,
                hover_data=["wilayah", "pu_zone", "do_zone", "jam", "anomaly_score"],
                labels={x_col: x_lbl, y_col: y_lbl, "kategori_anomali": "Kategori"},
            )
            ui.apply_editorial_chart(
                fig_scatter,
                f"Sebaran IsolationForest — {scatter_mode}",
                x_lbl,
                y_lbl,
                height=390,
            )
            st.plotly_chart(fig_scatter, width="stretch")

st.markdown('<hr class="tp-hairline" />', unsafe_allow_html=True)

target_choice = (
    st.segmented_control(
        "Target Prediksi Model",
        options=["Tarif (USD)", "Durasi (Menit)"],
        default="Tarif (USD)",
        key="ctrl_target_model",
    )
    or "Tarif (USD)"
)

bot_left, bot_right = st.columns([1.05, 1.25], gap="large")
with bot_left:
    df_fi = ui.fetch_feature_importance(con, target=target_choice)
    if not df_fi.is_empty():
        fig_fi = px.bar(
            df_fi.to_pandas(),
            x="importance_mean",
            y="fitur",
            error_x="importance_std",
            orientation="h",
            labels={"importance_mean": "Importance", "fitur": ""},
        )
        fig_fi.update_traces(marker_color=ui.COLOR_ACCENT)
        ui.apply_editorial_chart(
            fig_fi,
            f"Feature Importance — {target_choice}",
            "Skor Permutation",
            "",
            height=330,
            horizontal_labels=True,
        )
        fig_fi.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_fi, width="stretch")

    df_metrics = ui.fetch_model_metrics(con)
    if not df_metrics.is_empty():
        ui.render_section_heading("Metrik Evaluasi Temporal Split", "bar-chart-2")
        st.dataframe(df_metrics.to_pandas(), width="stretch", hide_index=True, height=145)

with bot_right:
    df_preds = ui.fetch_model_predictions(con, wilayah=filters["wilayah"], limit=1500)
    if df_preds.is_empty():
        ui.render_empty_state()
    else:
        if target_choice == "Tarif (USD)":
            act_col, pred_col, unit_lbl = "actual_fare", "predicted_fare", "USD"
        else:
            act_col, pred_col, unit_lbl = "actual_duration", "predicted_duration", "Menit"

        df_preds_pd = df_preds.to_pandas()
        fig_pred = px.scatter(
            df_preds_pd,
            x=act_col,
            y=pred_col,
            color="wilayah",
            color_discrete_sequence=ui.PALETTE_DISCRETE,
            opacity=0.55,
            hover_data=["kategori_jarak", "jam", "trip_distance"],
            labels={act_col: f"Aktual ({unit_lbl})", pred_col: f"Prediksi ({unit_lbl})", "wilayah": "Borough"},
        )
        axis_max = float(max(df_preds_pd[act_col].max(), df_preds_pd[pred_col].max()))
        fig_pred.add_trace(
            go.Scatter(
                x=[0.0, axis_max],
                y=[0.0, axis_max],
                mode="lines",
                name="Ideal (y=x)",
                line={"color": "#cbd5e1", "dash": "dash", "width": 1.2},
            )
        )
        ui.apply_editorial_chart(
            fig_pred,
            f"Aktual vs Prediksi — {target_choice}",
            f"Aktual ({unit_lbl})",
            f"Prediksi ({unit_lbl})",
            height=520,
        )
        st.plotly_chart(fig_pred, width="stretch")
