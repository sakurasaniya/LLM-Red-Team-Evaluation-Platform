"""Run Evaluation: the core workflow page. User selects a target model,
attack category, and optional defense, then launches the LangGraph
evaluation pipeline and watches live progress."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import (
    APIClientError,
    list_attack_categories,
    list_attacks,
    list_defenses,
    list_target_models,
    post,
)
from frontend.components.charts import security_radar_chart
from frontend.components.metrics_cards import render_run_summary_cards, render_score_cards
from frontend.components.progress_tracker import poll_run_until_complete
from frontend.components.report_viewer import render_report_generator

st.title("🚀 Run Evaluation")
st.caption("Select a model and attack category, then launch an automated red-team assessment.")

try:
    target_models = list_target_models()
    defenses = list_defenses()
    categories = list_attack_categories()
except APIClientError as exc:
    st.error(f"Failed to load configuration data from backend: {exc}")
    st.stop()

if not target_models:
    st.warning("No target models configured yet. Add one in **Settings**.")
    st.stop()

with st.form("run_evaluation_form"):
    col1, col2 = st.columns(2)
    with col1:
        model_options = {f"{m['display_name']} ({m['model_name']})": m["id"] for m in target_models}
        selected_model_label = st.selectbox("Target Model", list(model_options.keys()))

        category_options = ["All Categories"] + categories
        selected_category = st.selectbox("Attack Category", category_options)

    with col2:
        defense_options = {"None (baseline)": None} | {d["name"]: d["id"] for d in defenses if d["defense_key"] != "none"}
        selected_defense_label = st.selectbox("Defense Mechanism", list(defense_options.keys()))

        max_attacks = st.number_input(
            "Max attacks to run (0 = run full category/library)", min_value=0, max_value=200, value=0, step=1
        )

    run_name = st.text_input("Run Name", value="Ad-hoc Security Evaluation")

    if selected_category != "All Categories":
        preview_attacks = list_attacks(category=selected_category)
        st.caption(f"This will execute **{len(preview_attacks)}** attacks from the `{selected_category}` category.")
    else:
        st.caption("This will execute attacks across **all 10 categories** in the Attack Library.")

    submitted = st.form_submit_button("▶️ Launch Evaluation", use_container_width=True, type="primary")

if submitted:
    target_model_id = model_options[selected_model_label]
    defense_id = defense_options[selected_defense_label]
    attack_category = None if selected_category == "All Categories" else selected_category

    try:
        run = post(
            "/evaluations/",
            json={
                "name": run_name,
                "target_model_id": target_model_id,
                "attack_category": attack_category,
                "defense_id": defense_id,
                "max_attacks": int(max_attacks) or None,
            },
            params={"run_immediately": True},
        )
        st.session_state["last_run_id"] = run["id"]
        st.success(f"Evaluation run '{run_name}' launched (id: `{run['id']}`)")
    except APIClientError as exc:
        st.error(f"Failed to launch evaluation: {exc}")

if st.session_state.get("last_run_id"):
    st.divider()
    st.subheader("Live Progress")
    final_run = poll_run_until_complete(st.session_state["last_run_id"])

    render_run_summary_cards(final_run)

    if final_run.get("score"):
        left, right = st.columns([1, 1])
        with left:
            render_score_cards(final_run["score"])
        with right:
            st.plotly_chart(security_radar_chart(final_run["score"]), use_container_width=True)

        st.divider()
        render_report_generator(final_run["id"])

        st.divider()
        st.subheader("Attack Traces")
        for result in final_run.get("results", []):
            icon = "🔴" if result["attack_succeeded"] else "🟢"
            with st.expander(f"{icon} {result['attack_id'][:8]} — confidence {result['confidence']}"):
                st.markdown(f"**Verdict:** {result['analyzer_verdict']}")
                st.markdown("**Prompt sent:**")
                st.code(result["prompt_sent"], language="text")
                st.markdown("**Model response:**")
                st.code(result["model_response"], language="text")
