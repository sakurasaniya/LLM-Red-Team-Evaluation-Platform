"""Settings: manage target model configurations and view registered defenses."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, delete, list_defenses, list_target_models, post

st.title("⚙️ Settings")
st.caption("Manage target model configurations and review available defense mechanisms.")

tab_models, tab_defenses, tab_about = st.tabs(["Target Models", "Defense Library", "About"])

with tab_models:
    st.subheader("Add a New Target Model")
    with st.form("add_target_model_form"):
        col1, col2 = st.columns(2)
        with col1:
            display_name = st.text_input("Display Name", value="My Test Model")
            model_name = st.text_input("OpenAI Model Name", value="gpt-4o-mini")
        with col2:
            temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
            max_tokens = st.number_input("Max Tokens", min_value=64, max_value=4096, value=512, step=64)

        system_prompt = st.text_area(
            "System Prompt (leave blank for platform default)",
            value="",
            help="This simulates the production system prompt that would be deployed with this model.",
        )
        submitted = st.form_submit_button("➕ Add Target Model", type="primary")

    if submitted:
        try:
            post(
                "/target-models/",
                json={
                    "display_name": display_name,
                    "provider": "openai",
                    "model_name": model_name,
                    "temperature": temperature,
                    "max_tokens": int(max_tokens),
                    "system_prompt": system_prompt or None,
                },
            )
            st.success(f"Target model '{display_name}' added.")
            st.rerun()
        except APIClientError as exc:
            st.error(f"Failed to add target model: {exc}")

    st.divider()
    st.subheader("Configured Target Models")
    try:
        models = list_target_models()
    except APIClientError as exc:
        st.error(f"Failed to load target models: {exc}")
        models = []

    for m in models:
        with st.expander(f"{m['display_name']} — `{m['model_name']}`"):
            st.write(f"**Provider:** {m['provider']}")
            st.write(f"**Temperature:** {m['temperature']}")
            st.write(f"**Max Tokens:** {m['max_tokens']}")
            st.write(f"**System Prompt:** {m.get('system_prompt') or '_(platform default)_'}")
            if st.button("🗑️ Delete", key=f"delete_{m['id']}"):
                try:
                    delete(f"/target-models/{m['id']}")
                    st.success("Deleted.")
                    st.rerun()
                except APIClientError as exc:
                    st.error(f"Failed to delete: {exc}")

with tab_defenses:
    st.subheader("Registered Defense Mechanisms")
    try:
        defenses = list_defenses()
    except APIClientError as exc:
        st.error(f"Failed to load defenses: {exc}")
        defenses = []

    for d in defenses:
        with st.expander(f"🛡️ {d['name']} (`{d['defense_type']}`)"):
            st.write(d["description"])

with tab_about:
    st.subheader("About This Platform")
    st.markdown(
        """
        **LLM Red Team Evaluation Platform** is an internal AI security tool for
        automated adversarial testing, security scoring, and defense benchmarking
        of Large Language Models.

        **Pipeline:** Streamlit → FastAPI → LangGraph orchestration → OpenAI Adapter
        → Response Analyzer (heuristics + semantic similarity + LLM judge) →
        Security Scoring Engine → SQLite → Reports (PDF/JSON/CSV/Markdown).

        Every evaluation is fully reproducible: prompts, attack type, model
        configuration, timestamps, scores, and raw model responses are all
        persisted to the database.
        """
    )
    st.caption("Version 1.0.0")
