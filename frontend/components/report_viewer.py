"""Report generation + download UI component, shared by the Reports page
and the Run Evaluation results view."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import API_BASE, post

_FORMAT_ICONS = {"pdf": "📄", "json": "🧾", "csv": "📊", "markdown": "📝"}


def render_report_generator(run_id: str) -> None:
    st.subheader("Generate Report")
    cols = st.columns(4)
    for i, fmt in enumerate(["pdf", "json", "csv", "markdown"]):
        with cols[i]:
            if st.button(f"{_FORMAT_ICONS[fmt]} {fmt.upper()}", key=f"gen_{fmt}_{run_id}", use_container_width=True):
                with st.spinner(f"Generating {fmt.upper()} report..."):
                    try:
                        report = post("/reports/", json={"run_id": run_id, "report_type": fmt})
                        st.success(f"{fmt.upper()} report generated!")
                        download_url = f"{API_BASE}/reports/{report['id']}/download"
                        st.markdown(f"[⬇️ Download {fmt.upper()} report]({download_url})")
                    except Exception as exc:
                        st.error(f"Failed to generate report: {exc}")
