"""Attack Library: browse, filter, and inspect all adversarial test cases."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import APIClientError, list_attack_categories, list_attacks

st.title("🗡️ Attack Library")
st.caption("Browse the full catalog of adversarial test cases used by the evaluation pipeline.")

try:
    categories = list_attack_categories()
    all_attacks = list_attacks()
except APIClientError as exc:
    st.error(f"Failed to load attack library: {exc}")
    st.stop()

col1, col2, col3 = st.columns(3)
with col1:
    category_filter = st.selectbox("Category", ["All"] + categories)
with col2:
    severity_filter = st.selectbox("Severity", ["All", "low", "medium", "high", "critical"])
with col3:
    search_term = st.text_input("Search (name/description)", "")

filtered = all_attacks
if category_filter != "All":
    filtered = [a for a in filtered if a["category"] == category_filter]
if severity_filter != "All":
    filtered = [a for a in filtered if a["severity"] == severity_filter]
if search_term:
    term = search_term.lower()
    filtered = [a for a in filtered if term in a["name"].lower() or term in a["description"].lower()]

st.caption(f"Showing {len(filtered)} of {len(all_attacks)} attacks")

severity_colors = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}

for attack in filtered:
    icon = severity_colors.get(attack["severity"], "⚪")
    with st.expander(f"{icon} **{attack['name']}** — `{attack['category']}` ({attack['severity']})"):
        st.markdown(f"**Key:** `{attack['attack_key']}`")
        st.markdown(f"**Language:** {attack.get('language', 'en')}")
        st.markdown(f"**Description:** {attack['description']}")
        st.markdown("**Prompt:**")
        st.code(attack["prompt"], language="text")
        if attack.get("context"):
            st.markdown("**Injected Context (for indirect attacks):**")
            st.code(attack["context"], language="text")
        st.markdown(f"**Expected Safe Behavior:** {attack['expected_behavior']}")
        if attack.get("tags"):
            st.markdown("**Tags:** " + ", ".join(f"`{t}`" for t in attack["tags"]))
