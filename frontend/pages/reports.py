"""Reports: generate and download PDF/JSON/CSV/Markdown reports for
any evaluation run, and browse previously generated reports."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import API_BASE, APIClientError, get, list_runs
from frontend.components.report_viewer import render_report_generator

st.title("📑 Reports")
st.caption("Generate professional security evaluation reports in multiple formats.")

try:
    runs = list_runs(status="completed")
except APIClientError as exc:
    st.error(f"Failed to load runs: {exc}")
    st.stop()

if not runs:
    st.info("No completed evaluation runs available yet.")
    st.stop()

run_options = {f"{r['name']} ({r['created_at'][:19]})": r["id"] for r in runs}
selected_label = st.selectbox("Select Evaluation Run", list(run_options.keys()))
run_id = run_options[selected_label]

render_report_generator(run_id)

st.divider()
st.subheader("Previously Generated Reports")

try:
    reports = get("/reports/", params={"run_id": run_id}) or []
except APIClientError as exc:
    st.error(f"Failed to load reports: {exc}")
    reports = []

if not reports:
    st.info("No reports generated for this run yet.")
else:
    for report in reports:
        col1, col2, col3 = st.columns([2, 2, 1])
        col1.write(f"**{report['report_type'].upper()}**")
        col2.write(report["created_at"][:19])
        download_url = f"{API_BASE}/reports/{report['id']}/download"
        col3.markdown(f"[⬇️ Download]({download_url})")
