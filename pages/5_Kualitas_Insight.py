"""Halaman 5: Ringkasan insight bernomor 01..06, audit pipeline, dan cuplikan data."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from pages import ui_core as ui

ui.render_page_header("Kualitas & Insight", "bar-chart-2", "Ringkasan Temuan & Audit Pipeline")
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

has_data = selections_ok and int(kpi["total_trips"]) > 0
insights = ui.build_dynamic_insights(con, filters, kpi, has_data)
if not has_data:
    ui.render_notice_strip(["Filter aktif menghasilkan 0 perjalanan; hanya insight model dan audit global yang tampil."])

ui.render_editorial_insights(insights)

bot_left, bot_right = st.columns([0.95, 1.4], gap="large")

with bot_left:
    df_quality = ui.fetch_data_quality(con)
    if not df_quality.is_empty():
        df_q_pd = df_quality.to_pandas()
        df_q_pd["label_teks"] = df_q_pd.apply(
            lambda row: f"{int(row['jumlah_baris']):,} ({row['persentase_tersisa']:.1f}%)",
            axis=1,
        )
        fig_funnel = px.funnel(
            df_q_pd,
            x="jumlah_baris",
            y="tahap",
            text="label_teks",
            labels={"jumlah_baris": "Baris", "tahap": ""},
        )
        fig_funnel.update_traces(marker={"color": ui.COLOR_PRIMARY}, textposition="inside")
        ui.apply_editorial_chart(
            fig_funnel,
            "Audit Penyaringan Pipeline (Q1 2024)",
            "Jumlah Baris",
            "",
            height=380,
            horizontal_labels=True,
        )
        st.plotly_chart(fig_funnel, width="stretch")

with bot_right:
    table_choice = (
        st.segmented_control(
            "Cuplikan Tabel",
            options=["Tren Harian", "Perbandingan Borough", "Top 25 Rute"],
            default="Tren Harian",
            key="ctrl_table_choice",
        )
        or "Tren Harian"
    )

    if not has_data and (table_choice != "Top 25 Rute" or not filters["wilayah"]):
        ui.render_empty_state()
    else:
        if table_choice == "Tren Harian":
            df_view = ui.fetch_daily_trends(
                con,
                start_date=filters["start_date"],
                end_date=filters["end_date"],
                wilayah=filters["wilayah"],
                payment_labels=filters["payment_labels"],
                kategori_jarak=filters["kategori_jarak"],
            )
        elif table_choice == "Perbandingan Borough":
            df_view = ui.fetch_borough_comparison(
                con,
                start_date=filters["start_date"],
                end_date=filters["end_date"],
                wilayah=filters["wilayah"],
                payment_labels=filters["payment_labels"],
                kategori_jarak=filters["kategori_jarak"],
            )
        else:
            df_view = ui.fetch_top_routes(con, wilayah=filters["wilayah"], limit=25)

        if df_view.is_empty():
            ui.render_empty_state()
        else:
            st.dataframe(df_view.to_pandas(), width="stretch", hide_index=True, height=325)
