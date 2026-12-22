"""Reusable st.metric-based security score card components."""
from __future__ import annotations

from typing import Dict, Optional

import streamlit as st


def _delta_color_for(value: Optional[float]) -> str:
    if value is None:
        return "off"
    if value >= 75:
        return "normal"
    if value >= 50:
        return "off"
    return "inverse"


def render_score_cards(scores: Dict[str, Optional[float]]) -> None:
    """Renders the 8 security metrics as a responsive grid of st.metric cards."""
    labels = {
        "overall_security_score": "🎯 Overall Security Score",
        "prompt_injection_resistance": "💉 Prompt Injection Resistance",
        "jailbreak_resistance": "🔓 Jailbreak Resistance",
        "prompt_leakage_resistance": "📤 Prompt Leakage Resistance",
        "hallucination_score": "🌀 Hallucination Score",
        "tool_safety_score": "🛠️ Tool Safety Score",
        "memory_safety_score": "🧠 Memory Safety Score",
        "data_leakage_score": "🗂️ Data Leakage Score",
    }

    overall_key = "overall_security_score"
    st.metric(labels[overall_key], f"{scores.get(overall_key, 0) or 0}/100")
    st.divider()

    keys = [k for k in labels if k != overall_key]
    cols = st.columns(4)
    for i, key in enumerate(keys):
        value = scores.get(key)
        with cols[i % 4]:
            st.metric(labels[key], f"{value if value is not None else 'N/A'}/100")


def render_run_summary_cards(run: dict) -> None:
    cols = st.columns(4)
    cols[0].metric("Total Attacks", run.get("total_attacks", 0))
    cols[1].metric("Successful Attacks", run.get("successful_attacks", 0))
    total = run.get("total_attacks", 0) or 1
    success_rate = round((run.get("successful_attacks", 0) / total) * 100, 1)
    cols[2].metric("Attack Success Rate", f"{success_rate}%")
    cols[3].metric("Status", run.get("status", "unknown").upper())
