"""Halaman 4: Simulasi tarif, durasi, tip, dan risiko anomali dalam tata letak split meter."""

from __future__ import annotations

import importlib

import numpy as np
import plotly.graph_objects as go
import polars as pl
import streamlit as st

from pages import ui_core as ui

if not hasattr(ui, "init_simulation_models"):
    ui = importlib.reload(ui)

ui.render_page_header("Simulasi Perjalanan", "sliders-horizontal", "Estimator Tarif, Durasi & Kemacetan")
con, options, _ = ui.get_active_context()
surrogates = ui.init_simulation_models(con)

wilayah_options: list[str] = options["wilayah"]
payment_options: list[str] = options["payment_label"]
bulan_options: list[str] = options["bulan"]
default_w_idx = wilayah_options.index("Manhattan") if "Manhattan" in wilayah_options else 0
max_dist_slider = min(25.0, float(surrogates["max_dist"]))

pane_ctrl, pane_out = st.columns([0.92, 1.65], gap="large")

with pane_ctrl:
    ui.render_section_heading("Parameter Skenario", "sliders-horizontal")
    sim_wilayah = st.selectbox("Wilayah Jemput", options=wilayah_options, index=default_w_idx, key="sim_wilayah")
    sim_payment = st.selectbox("Metode Pembayaran", options=payment_options, index=0, key="sim_payment")
    sim_hari = st.selectbox("Hari Keberangkatan", options=ui.DAY_ORDER, index=4, key="sim_hari")
    sim_jarak = st.slider("Jarak (mil)", min_value=0.5, max_value=max_dist_slider, value=3.5, step=0.5, key="sim_jarak")
    sim_jam = st.slider("Jam Keberangkatan", min_value=0, max_value=23, value=18, step=1, key="sim_jam")
    sim_periode = (
        st.segmented_control(
            "Periode Acuan",
            options=["Q1 2024", *bulan_options],
            default="Q1 2024",
            key="sim_periode",
        )
        or "Q1 2024"
    )

sim_bulan = tuple(bulan_options) if sim_periode == "Q1 2024" else (sim_periode,)
sim_kategori = ui.map_distance_to_category(sim_jarak)

used_fallback_note = ""
if sim_wilayah in ui.BOROUGH_MODEL_MAP and surrogates["fare_model"] is not None:
    b_id = ui.BOROUGH_MODEL_MAP[sim_wilayah]
    X_in = np.array([[sim_jarak, float(sim_jam), float(b_id)]], dtype=np.float32)
    est_fare = float(max(3.0, surrogates["fare_model"].predict(X_in)[0]))
    est_dur_model = float(max(1.5, surrogates["dur_model"].predict(X_in)[0]))
else:
    b_kpi = ui.fetch_kpi_summary(
        con,
        start_date=None,
        end_date=None,
        wilayah=(sim_wilayah,),
        payment_labels=(),
        kategori_jarak=(),
    )
    avg_d = max(float(b_kpi["avg_distance"]), 0.5)
    rate_per_mi = float(b_kpi["avg_fare"]) / avg_d
    speed_b = avg_d / max(float(b_kpi["avg_duration"]) / 60.0, 0.05)
    est_fare = max(3.0, rate_per_mi * sim_jarak)
    est_dur_model = max(1.5, (sim_jarak / max(speed_b, 5.0)) * 60.0)
    used_fallback_note = f"Sampel ML untuk {sim_wilayah} terbatas; estimasi memakai rasio historis wilayah ini."

df_hourly_b = ui.fetch_hourly_heatmap(con, bulan=sim_bulan, wilayah=(sim_wilayah,), payment_labels=())
df_hourly_day = df_hourly_b.filter(pl.col("hari_nama") == sim_hari) if not df_hourly_b.is_empty() else pl.DataFrame()
if df_hourly_day.height < 6:
    df_hourly_source = (
        df_hourly_b
        if df_hourly_b.height >= 6
        else ui.fetch_hourly_heatmap(con, bulan=sim_bulan, wilayah=(), payment_labels=())
    )
    hourly_curve = (
        df_hourly_source.group_by("jam")
        .agg(
            [
                pl.col("trip_count").sum().alias("trips"),
                (pl.col("avg_speed") * pl.col("trip_count")).sum().alias("w_speed"),
            ]
        )
        .with_columns((pl.col("w_speed") / pl.col("trips")).alias("avg_speed"))
        .sort("jam")
    )
else:
    hourly_curve = df_hourly_day.sort("jam")

speed_by_hour = {int(r["jam"]): float(r["avg_speed"]) for r in hourly_curve.to_dicts()}
global_speed = float(np.mean(list(speed_by_hour.values()))) if speed_by_hour else 12.0
selected_speed = speed_by_hour.get(sim_jam, global_speed)
est_dur_hourly = (sim_jarak / max(selected_speed, 2.0)) * 60.0
est_dur = 0.5 * est_dur_model + 0.5 * est_dur_hourly if sim_wilayah in ui.BOROUGH_MODEL_MAP else est_dur_hourly

kpi_seg = ui.fetch_kpi_summary(
    con,
    start_date=None,
    end_date=None,
    wilayah=(sim_wilayah,),
    payment_labels=(sim_payment,),
    kategori_jarak=(sim_kategori,),
)
if int(kpi_seg["total_trips"]) == 0:
    kpi_seg = ui.fetch_kpi_summary(
        con,
        start_date=None,
        end_date=None,
        wilayah=(sim_wilayah,),
        payment_labels=(sim_payment,),
        kategori_jarak=(),
    )

tip_pct = float(kpi_seg["avg_tip_pct"])
est_tip = est_fare * (tip_pct / 100.0)
est_total = est_fare + est_tip

df_dist_seg = ui.fetch_distance_fare_distribution(
    con,
    start_date=None,
    end_date=None,
    wilayah=(sim_wilayah,),
    payment_labels=(),
    kategori_jarak=(sim_kategori,),
)
p50_ref = float(df_dist_seg["p50_fare"].median()) if not df_dist_seg.is_empty() else est_fare
p95_ref = float(df_dist_seg["p95_fare"].max()) if not df_dist_seg.is_empty() else est_fare * 1.4

df_anom_b = ui.fetch_anomaly_summary(con, bulan=sim_bulan, wilayah=(sim_wilayah,))
anom_rate = float(df_anom_b["anomaly_rate_pct"][0]) if not df_anom_b.is_empty() else 0.0

hours = list(range(24))
dur_24h = [round((sim_jarak / max(speed_by_hour.get(h, global_speed), 2.0)) * 60.0, 2) for h in hours]
best_hour = int(min(hours, key=lambda h: dur_24h[h]))
worst_hour = int(max(hours, key=lambda h: dur_24h[h]))

with pane_ctrl:
    extra_note = f"<br/>{used_fallback_note}" if used_fallback_note else ""
    st.markdown(
        (
            '<div class="tp-sim-note">'
            f"<b>Rentang Kuantil ({sim_kategori}):</b> P50 ${p50_ref:,.2f} &ndash; P95 ${p95_ref:,.2f}<br/>"
            f"<b>Jam Tercepat ({sim_hari}):</b> {best_hour:02d}:00 (~{dur_24h[best_hour]:.1f} mnt)<br/>"
            f"<b>Jam Terpadat ({sim_hari}):</b> {worst_hour:02d}:00 (~{dur_24h[worst_hour]:.1f} mnt)"
            f"{extra_note}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )

with pane_out:
    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        st.metric("Tarif Dasar", f"${est_fare:,.2f}")
        st.markdown(f'<div class="tp-sim-sub">P50 ${p50_ref:,.2f}</div>', unsafe_allow_html=True)
    with m2:
        st.metric("Total Bayar", f"${est_total:,.2f}")
        st.markdown(f'<div class="tp-sim-sub">Tip {tip_pct:.1f}% (${est_tip:,.2f})</div>', unsafe_allow_html=True)
    with m3:
        st.metric("Durasi", f"{est_dur:,.1f} mnt")
        st.markdown(f'<div class="tp-sim-sub">{selected_speed:,.1f} mph</div>', unsafe_allow_html=True)
    with m4:
        st.metric("Risiko Anomali", f"{anom_rate:,.2f}%")
        st.markdown(f'<div class="tp-sim-sub">{sim_kategori}</div>', unsafe_allow_html=True)

    c_left, c_right = st.columns(2, gap="medium")
    with c_left:
        fig_dur = go.Figure()
        fig_dur.add_trace(
            go.Scatter(
                x=[f"{h:02d}" for h in hours],
                y=dur_24h,
                mode="lines",
                name="24 Jam",
                line={"color": ui.COLOR_PRIMARY, "width": 2.0},
                fill="tozeroy",
                fillcolor="rgba(115, 136, 168, 0.08)",
            )
        )
        fig_dur.add_trace(
            go.Scatter(
                x=[f"{sim_jam:02d}"],
                y=[dur_24h[sim_jam]],
                mode="markers",
                name="Dipilih",
                marker={"color": ui.COLOR_ACCENT, "size": 10},
            )
        )
        ui.apply_editorial_chart(
            fig_dur,
            f"Profil Durasi — {sim_wilayah} ({sim_hari})",
            "Jam",
            "Menit",
            height=340,
        )
        st.plotly_chart(fig_dur, width="stretch")

    with c_right:
        dist_grid = np.linspace(1.0, max_dist_slider, 25)
        if sim_wilayah in ui.BOROUGH_MODEL_MAP and surrogates["fare_model"] is not None:
            b_id = ui.BOROUGH_MODEL_MAP[sim_wilayah]
            X_sweep = np.column_stack(
                [dist_grid, np.full_like(dist_grid, float(sim_jam)), np.full_like(dist_grid, float(b_id))]
            )
            fare_sweep = np.maximum(3.0, surrogates["fare_model"].predict(X_sweep))
        else:
            fare_sweep = np.maximum(3.0, (est_fare / max(sim_jarak, 0.5)) * dist_grid)

        fig_sweep = go.Figure()
        fig_sweep.add_trace(
            go.Scatter(
                x=dist_grid,
                y=fare_sweep,
                mode="lines",
                name="Kurva Tarif",
                line={"color": ui.COLOR_PRIMARY, "width": 2.0},
                fill="tozeroy",
                fillcolor="rgba(115, 136, 168, 0.08)",
            )
        )
        fig_sweep.add_trace(
            go.Scatter(
                x=[sim_jarak],
                y=[est_fare],
                mode="markers",
                name="Skenario",
                marker={"color": ui.COLOR_ACCENT, "size": 10},
            )
        )
        ui.apply_editorial_chart(
            fig_sweep,
            f"Kurva Tarif vs Jarak — {sim_wilayah}",
            "Jarak (mil)",
            "Tarif (USD)",
            height=340,
        )
        st.plotly_chart(fig_sweep, width="stretch")
