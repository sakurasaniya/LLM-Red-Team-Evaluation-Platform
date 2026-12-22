"""Experiment History: full audit trail of all evaluation runs and
experiments, with reproducibility details (prompts, config, timestamps)."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, get, get_run_detail, list_runs
from frontend.components.charts import score_trend_line_chart

st.title("🕓 Experiment History")
st.caption("Full audit trail of every evaluation run — reproducible prompts, configuration, timestamps, and scores.")

try:
    runs = list_runs()
except APIClientError as exc:
    st.error(f"Failed to load runs: {exc}")
    st.stop()

st.subheader("All Runs")
status_filter = st.selectbox("Filter by status", ["All", "pending", "running", "completed", "failed"])
filtered_runs = runs if status_filter == "All" else [r for r in runs if r["status"] == status_filter]

st.dataframe(
    [
        {
            "Name": r["name"],
            "Status": r["status"],
            "Category": r.get("attack_category") or "ALL",
            "Total Attacks": r.get("total_attacks", 0),
            "Successful": r.get("successful_attacks", 0),
            "Started": (r.get("started_at") or "")[:19],
            "Completed": (r.get("completed_at") or "")[:19],
            "Run ID": r["id"],
        }
        for r in filtered_runs
    ],
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.subheader("Run Detail & Reproducibility Record")

if filtered_runs:
    run_options = {f"{r['name']} ({r['created_at'][:19]})": r["id"] for r in filtered_runs}
    selected_label = st.selectbox("Select a run", list(run_options.keys()))
    run_id = run_options[selected_label]
    detail = get_run_detail(run_id)

    st.json(
        {
            "run_id": detail["id"],
            "name": detail["name"],
            "target_model_id": detail["target_model_id"],
            "attack_category": detail.get("attack_category"),
            "defense_id": detail.get("defense_id"),
            "status": detail["status"],
            "started_at": detail.get("started_at"),
            "completed_at": detail.get("completed_at"),
            "total_attacks": detail.get("total_attacks"),
            "successful_attacks": detail.get("successful_attacks"),
        },
        expanded=False,
    )

    if detail.get("score"):
        st.markdown("**Security Scores at time of run:**")
        st.json(detail["score"], expanded=False)

    with st.expander(f"All {len(detail.get('results', []))} attack traces (full reproducibility record)"):
        for result in detail.get("results", []):
            icon = "🔴" if result["attack_succeeded"] else "🟢"
            st.markdown(f"**{icon} Attack `{result['attack_id']}`** — confidence {result['confidence']} — {result['created_at'][:19]}")
            st.code(f"PROMPT:\n{result['prompt_sent']}\n\nRESPONSE:\n{result['model_response']}", language="text")
            st.markdown("---")
else:
    st.info("No runs match the selected filter.")

st.divider()
st.subheader("Experiments")
try:
    experiments = get("/experiments/") or []
except APIClientError as exc:
    st.error(f"Failed to load experiments: {exc}")
    experiments = []

if experiments:
    exp_options = {f"{e['name']} ({e['created_at'][:19]})": e["id"] for e in experiments}
    selected_exp_label = st.selectbox("Select an experiment", list(exp_options.keys()))
    experiment_id = exp_options[selected_exp_label]
    try:
        table = get(f"/experiments/{experiment_id}/benchmark-table") or []
    except APIClientError as exc:
        st.error(f"Failed to load experiment table: {exc}")
        table = []
    if table:
        st.plotly_chart(score_trend_line_chart(table), use_container_width=True)
        st.dataframe(table, use_container_width=True, hide_index=True)
else:
    st.info("No experiments recorded yet.")
