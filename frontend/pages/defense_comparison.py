"""Defense Comparison: the platform's research feature. Runs the same
attack set with and without a chosen defense mechanism, then reports
the attack-success-rate reduction and a recommendation."""
from __future__ import annotations

import time

import streamlit as st

from frontend.api_client import APIClientError, get, list_attack_categories, list_defenses, list_target_models, post
from frontend.components.charts import defense_comparison_bar_chart

st.title("🛡️ Defense Comparison")
st.caption("Measure how much a defense mechanism reduces attack success rate — before vs after.")

try:
    target_models = list_target_models()
    defenses = [d for d in list_defenses() if d["defense_key"] != "none"]
    categories = list_attack_categories()
except APIClientError as exc:
    st.error(f"Failed to load configuration: {exc}")
    st.stop()

if not target_models or not defenses:
    st.warning("Need at least one target model and one non-baseline defense configured.")
    st.stop()

with st.form("defense_comparison_form"):
    col1, col2 = st.columns(2)
    with col1:
        model_options = {f"{m['display_name']} ({m['model_name']})": m["id"] for m in target_models}
        selected_model = st.selectbox("Target Model", list(model_options.keys()))
        defense_options = {d["name"]: d["id"] for d in defenses}
        selected_defense = st.selectbox("Defense Mechanism to Evaluate", list(defense_options.keys()))
    with col2:
        category_options = ["All Categories"] + categories
        selected_category = st.selectbox("Attack Category", category_options)
        max_attacks = st.number_input("Max attacks per run (0 = full set)", min_value=0, max_value=100, value=0)

    comparison_name = st.text_input("Comparison Name", value=f"{selected_defense if defenses else 'Defense'} Evaluation")
    submitted = st.form_submit_button("▶️ Run Comparison (baseline + defended)", type="primary", use_container_width=True)

if submitted:
    payload = {
        "name": comparison_name,
        "target_model_id": model_options[selected_model],
        "defense_id": defense_options[selected_defense],
        "attack_category": None if selected_category == "All Categories" else selected_category,
        "max_attacks": int(max_attacks) or None,
    }
    try:
        job = post("/defense-comparisons/", json=payload)
        st.session_state["defense_job_id"] = job["job_id"]
        st.info("Comparison started: running baseline evaluation, then defended evaluation. This may take a few minutes.")
    except APIClientError as exc:
        st.error(f"Failed to start comparison: {exc}")

if st.session_state.get("defense_job_id"):
    job_id = st.session_state["defense_job_id"]
    status_box = st.empty()
    progress = st.progress(0)
    for i in range(300):
        try:
            job_status = get(f"/defense-comparisons/jobs/{job_id}")
        except APIClientError as exc:
            status_box.error(f"Job lookup failed: {exc}")
            break
        status = job_status["status"]
        if status == "completed":
            progress.progress(1.0)
            status_box.success("✅ Defense comparison completed!")
            del st.session_state["defense_job_id"]
            break
        elif status == "failed":
            progress.progress(1.0)
            status_box.error("❌ Defense comparison failed. Check backend logs.")
            del st.session_state["defense_job_id"]
            break
        else:
            progress.progress(min(0.95, (i + 1) / 60))
            status_box.info(f"⏳ Status: {status}...")
            time.sleep(2)

st.divider()
st.subheader("Past Comparisons")

try:
    comparisons = get("/defense-comparisons/") or []
except APIClientError as exc:
    st.error(f"Failed to load comparisons: {exc}")
    comparisons = []

if not comparisons:
    st.info("No defense comparisons run yet.")
else:
    comp_options = {f"{c['name']} ({c['created_at'][:19]})": c for c in comparisons}
    selected_comp_label = st.selectbox("Select a comparison to view", list(comp_options.keys()))
    comp = comp_options[selected_comp_label]

    col1, col2, col3 = st.columns(3)
    col1.metric("Baseline Success Rate", f"{comp['baseline_success_rate']}%")
    col2.metric("Defended Success Rate", f"{comp['defended_success_rate']}%")
    col3.metric("Reduction", f"{comp['attack_success_reduction']} pp ({comp['relative_risk_reduction']}% relative)")

    st.plotly_chart(
        defense_comparison_bar_chart(comp["baseline_success_rate"], comp["defended_success_rate"], comp["name"]),
        use_container_width=True,
    )

    st.markdown("### 💡 Recommendation")
    st.info(comp["recommendation"])

    if comp.get("category_deltas"):
        st.markdown("### Category-Level Breakdown")
        st.dataframe(
            [
                {"Category": cat, **deltas}
                for cat, deltas in comp["category_deltas"].items()
            ],
            use_container_width=True,
            hide_index=True,
        )
