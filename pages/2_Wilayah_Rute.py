"""Halaman 2: Ranking rute zona, perbandingan borough, dan kuantil tarif."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import polars as pl
import streamlit as st

from pages import ui_core as ui

ui.render_page_header("Wilayah & Rute", "map-pin", "Distribusi Borough & Koridor Utama")
con, _, filters = ui.get_active_context()

if not ui.has_valid_selections(filters):
    ui.render_empty_state()
    st.stop()

df_comp = ui.fetch_borough_comparison(
    con,
    start_date=filters["start_date"],
    end_date=filters["end_date"],
    wilayah=filters["wilayah"],
    payment_labels=filters["payment_labels"],
    kategori_jarak=filters["kategori_jarak"],
)
df_dist = ui.fetch_distance_fare_distribution(
    con,
    start_date=filters["start_date"],
    end_date=filters["end_date"],
    wilayah=filters["wilayah"],
    payment_labels=filters["payment_labels"],
    kategori_jarak=filters["kategori_jarak"],
)

if df_comp.is_empty() and df_dist.is_empty():
    ui.render_empty_state()
    st.stop()

available_boroughs = sorted(df_dist["wilayah"].unique().to_list()) if not df_dist.is_empty() else []
default_b_idx = available_boroughs.index("Manhattan") if "Manhattan" in available_boroughs else 0

col_left, col_right = st.columns([1.05, 1.35], gap="large")

with col_left:
    top_n = st.slider("Top Rute", min_value=5, max_value=20, value=12, step=1, key="ctrl_top_n")
    df_routes = ui.fetch_top_routes(con, wilayah=filters["wilayah"], limit=top_n)
    if df_routes.is_empty():
        ui.render_empty_state(["Tidak ada rute untuk wilayah terpilih."])
    else:
        fig_routes = px.bar(
            df_routes.to_pandas(),
            x="trip_count",
            y="rute",
            orientation="h",
            color="avg_fare",
            color_continuous_scale=ui.COLOR_SCALE_SOFT,
            hover_data=["pu_borough", "do_borough", "avg_distance", "avg_duration"],
            labels={"trip_count": "Perjalanan", "rute": "Rute", "avg_fare": "Tarif ($)"},
        )
        ui.apply_editorial_chart(
            fig_routes,
            f"Top {top_n} Koridor Zona",
            "Jumlah Perjalanan",
            "",
            height=685,
            horizontal_labels=True,
        )
        fig_routes.update_yaxes(categoryorder="total ascending")
        fig_routes.update_coloraxes(colorbar={"thickness": 9})
        st.plotly_chart(fig_routes, width="stretch")

with col_right:
    comp_metric = (
        st.segmented_control(
            "Metrik Borough",
            options=["Volume", "Tip (%)", "Tarif (USD)"],
            default="Volume",
            key="ctrl_borough_metric",
        )
        or "Volume"
    )
    if not df_comp.is_empty():
        metric_map = {
            "Volume": ("trip_count", "Perjalanan"),
            "Tip (%)": ("avg_tip_pct", "Tip (%)"),
            "Tarif (USD)": ("avg_fare", "Tarif (USD)"),
        }
        comp_col, comp_y = metric_map[comp_metric]
        fig_comp = px.bar(
            df_comp.to_pandas(),
            x="wilayah",
            y=comp_col,
            color="payment_label",
            barmode="group",
            color_discrete_sequence=ui.PALETTE_DISCRETE,
            labels={"wilayah": "Borough", "payment_label": "Bayar", comp_col: comp_y},
        )
        ui.apply_editorial_chart(fig_comp, f"{comp_metric} per Borough & Pembayaran", "Borough", comp_y, height=325)
        st.plotly_chart(fig_comp, width="stretch")

    st.markdown('<hr class="tp-hairline" />', unsafe_allow_html=True)

    focus_borough = (
        st.selectbox(
            "Wilayah Kuantil",
            options=available_boroughs,
            index=default_b_idx,
            key="ctrl_focus_borough",
        )
        if available_boroughs
        else None
    )
    if not df_dist.is_empty() and focus_borough is not None:
        df_dist_focus = df_dist.filter(pl.col("wilayah") == focus_borough).to_pandas()
        order_index = {name: idx for idx, name in enumerate(ui.DISTANCE_ORDER)}
        df_dist_focus["sort_key"] = df_dist_focus["kategori_jarak"].map(lambda v: order_index.get(v, 99))
        df_dist_focus = df_dist_focus.sort_values("sort_key")

        fig_dist = go.Figure()
        for col_name, label, color in [
            ("p50_fare", "Median (P50)", ui.COLOR_MUTED),
            ("avg_fare", "Rata-rata", ui.COLOR_PRIMARY),
            ("p95_fare", "Persentil 95", ui.COLOR_ACCENT),
        ]:
            fig_dist.add_trace(
                go.Bar(x=df_dist_focus["kategori_jarak"], y=df_dist_focus[col_name], name=label, marker_color=color)
            )
        fig_dist.update_layout(barmode="group")
        min_f = float(df_dist_focus["min_fare"].min())
        max_f = float(df_dist_focus["max_fare"].max())
        ui.apply_editorial_chart(
            fig_dist,
            f"Kuantil Tarif — {focus_borough} (${min_f:,.2f}–${max_f:,.2f})",
            "Kategori Jarak",
            "Tarif (USD)",
            height=325,
        )
        st.plotly_chart(fig_dist, width="stretch")
