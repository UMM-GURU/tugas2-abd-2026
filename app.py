"""Entrypoint dan navigasi multi-halaman untuk dashboard TaxiPulse Analytics."""

from __future__ import annotations

import duckdb
import streamlit as st

from pages import ui_core as ui
from src import queries as q

st.set_page_config(
    page_title="TaxiPulse Analytics",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ui.inject_soft_dark_css()

try:
    con = ui.init_duckdb_warehouse()
    options = ui.fetch_filter_options(con)
except (duckdb.Error, OSError, RuntimeError, ValueError) as exc:
    ui.render_notice_strip(
        [
            f"Sumber dataset tidak dapat diakses (`{q.DEFAULT_HF_BASE_URI}`).",
            f"Detail: {exc}",
        ],
        icon_name="shield-alert",
    )
    st.stop()

if options["min_date"] is None or options["max_date"] is None:
    ui.render_notice_strip(
        ["Tabel agregasi harian tidak memiliki rentang tanggal."],
        icon_name="shield-alert",
    )
    st.stop()

st.session_state["db_con"] = con
st.session_state["filter_options"] = options
ui.render_sidebar_global_filters(options)

pages = [
    st.Page("pages/1_Ringkasan_Tren.py", title="Ringkasan & Tren", default=True),
    st.Page("pages/2_Wilayah_Rute.py", title="Wilayah & Rute"),
    st.Page("pages/3_Anomali_ML.py", title="Anomali & Model ML"),
    st.Page("pages/4_Simulasi.py", title="Simulasi"),
    st.Page("pages/5_Kualitas_Insight.py", title="Kualitas & Insight"),
]

pg = st.navigation(pages, position="top")
pg.run()
