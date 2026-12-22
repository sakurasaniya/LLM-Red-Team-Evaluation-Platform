"""Streamlit frontend entry point.

Uses `st.navigation` (Streamlit >= 1.36) to wire up the multipage app
with explicit ordering/icons, per the platform's information
architecture: Dashboard, Run Evaluation, Attack Library, Benchmark,
Defense Comparison, Reports, Experiment History, Settings.
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="LLM Red Team Evaluation Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from frontend.components.sidebar import render_sidebar  # noqa: E402

render_sidebar()

pages = [
    st.Page("pages/dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("pages/run_evaluation.py", title="Run Evaluation", icon="🚀"),
    st.Page("pages/attack_library.py", title="Attack Library", icon="🗡️"),
    st.Page("pages/benchmark.py", title="Benchmark", icon="📈"),
    st.Page("pages/defense_comparison.py", title="Defense Comparison", icon="🛡️"),
    st.Page("pages/reports.py", title="Reports", icon="📑"),
    st.Page("pages/experiment_history.py", title="Experiment History", icon="🕓"),
    st.Page("pages/settings.py", title="Settings", icon="⚙️"),
]

nav = st.navigation(pages)
nav.run()
