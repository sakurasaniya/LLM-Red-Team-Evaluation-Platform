"""Shared sidebar rendering: backend connectivity status + quick links."""
from __future__ import annotations

import streamlit as st

from frontend.api_client import BACKEND_API_URL, backend_is_reachable


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("## 🛡️ AI Red Team Platform")
        st.caption("Internal LLM security evaluation")

        if backend_is_reachable():
            st.success(f"Backend connected\n\n`{BACKEND_API_URL}`", icon="✅")
        else:
            st.error(f"Backend unreachable at\n\n`{BACKEND_API_URL}`\n\nStart the FastAPI server.", icon="⚠️")

        st.divider()
        st.caption("LLM Red Team Evaluation Platform v1.0")
        st.caption("OpenAI provider · LangGraph orchestration")
