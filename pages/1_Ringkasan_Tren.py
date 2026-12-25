"""Halaman 1: Ringkasan ledger KPI, tren harian, dan matriks jam sibuk."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from pages import ui_core as ui

ui.render_page_header("TaxiPulse Analytics", "trending-up", "NYC Yellow Taxi · Q1 2024")
con, _, filters = ui.get_active_context()
selections_ok = ui.has_valid_selections(filters)

if selections_ok:
    kpi = ui.fetch_kpi_summary(
        con,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
        kategori_jarak=filters["kategori_jarak"],
    )
else:
    kpi = {
        "total_trips": 0,
        "avg_fare": 0.0,
        "avg_distance": 0.0,
        "avg_duration": 0.0,
        "avg_tip_pct": 0.0,
        "total_revenue": 0.0,
    }

col1, col2, col3, col4 = st.columns(4, gap="medium")
col1.metric("Total Perjalanan", f"{int(kpi['total_trips']):,}")
col2.metric("Rata-rata Tarif", f"${float(kpi['avg_fare']):,.2f}")
col3.metric("Rata-rata Jarak", f"{float(kpi['avg_distance']):,.2f} mi")
col4.metric("Rata-rata Tip", f"{float(kpi['avg_tip_pct']):,.2f}%")

if not selections_ok or int(kpi["total_trips"]) == 0:
    ui.render_empty_state()
    st.stop()

col_left, col_right = st.columns([1.42, 1.0], gap="large")

with col_left:
    trend_metric = (
        st.segmented_control(
            "Metrik Tren Harian",
            options=["Volume", "Tarif (USD)"],
            default="Volume",
            key="ctrl_trend_metric",
        )
        or "Volume"
    )
    df_daily = ui.fetch_daily_trends(
        con,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        wilayah=filters["wilayah"],
        payment_labels=filters["payment_labels"],
        kategori_jarak=filters["kategori_jarak"],
    )
    if df_daily.is_empty():
        ui.render_empty_state()
    else:
        df_daily_pd = df_daily.to_pandas()
        if trend_metric == "Volume":
            daily_col, ma_col = "trip_count", "ma_7d_trips"
            y_label, chart_title = "Perjalanan", "Volume Harian & Moving Average 7 Hari"
        else:
            daily_col, ma_col = "avg_fare", "ma_7d_fare"
            y_label, chart_title = "Tarif (USD)", "Tarif Harian & Moving Average 7 Hari"

        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Scatter(
                x=df_daily_pd["tanggal"],
                y=df_daily_pd[daily_col],
                mode="lines",
                name="Harian",
                line={"color": ui.COLOR_MUTED, "width": 1.2},
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=df_daily_pd["tanggal"],
                y=df_daily_pd[ma_col],
                mode="lines",
                name="MA 7 Hari",
                line={"color": ui.COLOR_ACCENT, "width": 2.4},
                fill="tozeroy",
                fillcolor="rgba(201, 168, 106, 0.08)",
            )
        )
        ui.apply_editorial_chart(fig_trend, chart_title, "Tanggal", y_label, height=430)
        fig_trend.update_layout(hovermode="x unified")
        st.plotly_chart(fig_trend, width="stretch")

with col_right:
    heatmap_metric = (
        st.segmented_control(
            "Metrik Matriks Jam",
            options=["Kepadatan", "Kecepatan (mph)"],
            default="Kepadatan",
            key="ctrl_heatmap_metric",
        )
        or "Kepadatan"
    )
    if not filters["bulan"]:
        ui.render_empty_state(["Tidak ada bulan yang cocok dengan rentang tanggal terpilih."])
    else:
        df_hourly = ui.fetch_hourly_heatmap(
            con,
            bulan=filters["bulan"],
            wilayah=filters["wilayah"],
            payment_labels=filters["payment_labels"],
        )
        if df_hourly.is_empty():
            ui.render_empty_state()
        else:
            if heatmap_metric == "Kepadatan":
                val_col, cb_title, hm_title = "trip_count", "Trip", "Matriks Kepadatan per Jam"
            else:
                val_col, cb_title, hm_title = "avg_speed", "mph", "Matriks Kecepatan per Jam"

            df_hourly_pd = df_hourly.to_pandas()
            pivot_df = (
                df_hourly_pd.pivot(index="hari_nama", columns="jam", values=val_col)
                .reindex(index=ui.DAY_ORDER, columns=list(range(24)))
            )
            fig_heatmap = go.Figure(
                data=go.Heatmap(
                    z=pivot_df.values,
                    x=[f"{hour:02d}" for hour in pivot_df.columns],
                    y=pivot_df.index.tolist(),
                    colorscale=ui.COLOR_SCALE_SOFT,
                    xgap=2,
                    ygap=2,
                    colorbar={"title": cb_title, "thickness": 10},
                    hoverongaps=False,
                )
            )
            ui.apply_editorial_chart(fig_heatmap, hm_title, "Jam", "Hari", height=430)
            fig_heatmap.update_yaxes(autorange="reversed")
            st.plotly_chart(fig_heatmap, width="stretch")
