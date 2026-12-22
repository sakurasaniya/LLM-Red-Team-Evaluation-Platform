"""Benchmark: create experiments grouping multiple evaluation runs and
compare target models / configurations side-by-side."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, get, list_runs, post
from frontend.components.charts import benchmark_comparison_chart

st.title("📈 Benchmark & Experiment Comparison")
st.caption("Group evaluation runs into an experiment to compare security posture across models or configurations.")

tab_create, tab_view = st.tabs(["Create Experiment", "View Benchmark"])

with tab_create:
    try:
        runs = list_runs(status="completed")
    except APIClientError as exc:
        st.error(f"Failed to load runs: {exc}")
        runs = []

    if not runs:
        st.info("No completed runs available yet. Complete some evaluations first on the **Run Evaluation** page.")
    else:
        with st.form("create_experiment_form"):
            exp_name = st.text_input("Experiment Name", value="Model Comparison Benchmark")
            exp_description = st.text_area("Description", value="")
            run_options = {f"{r['name']} ({r['created_at'][:19]})": r["id"] for r in runs}
            selected_runs = st.multiselect("Select Completed Runs to Include", list(run_options.keys()))
            tags_input = st.text_input("Tags (comma-separated)", value="")

            submitted = st.form_submit_button("Create Experiment", type="primary")

        if submitted:
            if not selected_runs:
                st.warning("Select at least one run.")
            else:
                run_ids = [run_options[label] for label in selected_runs]
                tags = [t.strip() for t in tags_input.split(",") if t.strip()]
                try:
                    experiment = post(
                        "/experiments/",
                        json={"name": exp_name, "description": exp_description, "run_ids": run_ids, "tags": tags},
                    )
                    st.success(f"Experiment '{exp_name}' created (id: `{experiment['id']}`)")
                    st.session_state["last_experiment_id"] = experiment["id"]
                except APIClientError as exc:
                    st.error(f"Failed to create experiment: {exc}")

with tab_view:
    try:
        experiments = get("/experiments/") or []
    except APIClientError as exc:
        st.error(f"Failed to load experiments: {exc}")
        experiments = []

    if not experiments:
        st.info("No experiments created yet. Use the **Create Experiment** tab.")
    else:
        exp_options = {f"{e['name']} ({e['created_at'][:19]})": e["id"] for e in experiments}
        default_index = 0
        labels = list(exp_options.keys())
        if st.session_state.get("last_experiment_id") in exp_options.values():
            default_index = list(exp_options.values()).index(st.session_state["last_experiment_id"])

        selected_label = st.selectbox("Experiment", labels, index=default_index)
        experiment_id = exp_options[selected_label]

        metric_key = st.selectbox(
            "Metric to Compare",
            [
                "overall_security_score",
                "prompt_injection_resistance",
                "jailbreak_resistance",
                "prompt_leakage_resistance",
                "hallucination_score",
                "tool_safety_score",
                "memory_safety_score",
                "data_leakage_score",
            ],
        )

        try:
            table = get(f"/experiments/{experiment_id}/benchmark-table") or []
        except APIClientError as exc:
            st.error(f"Failed to load benchmark table: {exc}")
            table = []

        if table:
            st.plotly_chart(benchmark_comparison_chart(table, metric_key), use_container_width=True)
            st.dataframe(table, use_container_width=True, hide_index=True)
        else:
            st.info("This experiment has no runs with computed scores yet.")
