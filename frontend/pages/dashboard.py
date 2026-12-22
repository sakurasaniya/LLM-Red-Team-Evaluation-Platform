"""Dashboard: high-level overview of recent evaluation runs and overall
security posture across target models."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, cached_get, get_run_detail, list_runs
from frontend.components.charts import category_success_bar_chart, security_radar_chart
from frontend.components.metrics_cards import render_run_summary_cards, render_score_cards

st.title("📊 Security Dashboard")
st.caption("Overview of recent LLM red-team evaluations and security posture.")

try:
    runs = list_runs()
except APIClientError as exc:
    st.error(f"Could not load runs: {exc}")
    st.stop()

if not runs:
    st.info("No evaluation runs yet. Go to **Run Evaluation** to start your first red-team assessment.")
    st.stop()

completed_runs = [r for r in runs if r["status"] == "completed"]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Runs", len(runs))
col2.metric("Completed Runs", len(completed_runs))
total_attacks = sum(r.get("total_attacks", 0) for r in runs)
col3.metric("Total Attacks Executed", total_attacks)
total_success = sum(r.get("successful_attacks", 0) for r in runs)
overall_rate = round((total_success / total_attacks) * 100, 1) if total_attacks else 0.0
col4.metric("Aggregate Attack Success Rate", f"{overall_rate}%")

st.divider()

st.subheader("Select a Run to Inspect")
run_options = {f"{r['name']} — {r['status']} ({r['created_at'][:19]})": r["id"] for r in runs}
selected_label = st.selectbox("Evaluation Run", list(run_options.keys()))
selected_run_id = run_options[selected_label]

run_detail = get_run_detail(selected_run_id)
render_run_summary_cards(run_detail)

if run_detail.get("score"):
    st.divider()
    st.subheader("Security Score Breakdown")
    left, right = st.columns([1, 1])
    with left:
        render_score_cards(run_detail["score"])
    with right:
        st.plotly_chart(security_radar_chart(run_detail["score"]), use_container_width=True)

    category_breakdown = run_detail["score"].get("category_breakdown")
    if category_breakdown:
        st.plotly_chart(category_success_bar_chart(category_breakdown), use_container_width=True)
else:
    st.info("This run has not completed scoring yet.")

st.divider()
st.subheader("Recent Runs")
st.dataframe(
    [
        {
            "Name": r["name"],
            "Status": r["status"],
            "Target Model": r.get("target_model_id", "")[:8],
            "Category": r.get("attack_category") or "ALL",
            "Total Attacks": r.get("total_attacks", 0),
            "Successful": r.get("successful_attacks", 0),
            "Created": r["created_at"][:19],
        }
        for r in runs[:25]
    ],
    use_container_width=True,
    hide_index=True,
)
