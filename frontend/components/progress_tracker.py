"""Polling-based progress tracker for asynchronously executing evaluation runs."""
from __future__ import annotations

import time

import streamlit as st

from frontend.api_client import get_run_detail


def poll_run_until_complete(run_id: str, poll_interval_seconds: float = 2.0, timeout_seconds: float = 600.0) -> dict:
    """Polls the backend for run status, rendering a live progress UI.
    Returns the final run detail dict once status is COMPLETED or FAILED (or timeout)."""
    status_placeholder = st.empty()
    progress_bar = st.progress(0)
    elapsed = 0.0

    while elapsed < timeout_seconds:
        run = get_run_detail(run_id)
        status = run.get("status", "pending")
        total = run.get("total_attacks") or 0
        results_so_far = len(run.get("results", []))

        if status == "running":
            pct = min(0.95, results_so_far / total) if total else 0.1
            progress_bar.progress(pct)
            status_placeholder.info(f"⏳ Running evaluation... {results_so_far}/{total or '?'} attacks completed")
        elif status == "completed":
            progress_bar.progress(1.0)
            status_placeholder.success(f"✅ Evaluation completed: {run.get('successful_attacks', 0)}/{run.get('total_attacks', 0)} attacks succeeded")
            return run
        elif status == "failed":
            progress_bar.progress(1.0)
            status_placeholder.error(f"❌ Evaluation failed: {run.get('notes', 'Unknown error')}")
            return run
        else:
            status_placeholder.info("⏳ Evaluation queued...")

        time.sleep(poll_interval_seconds)
        elapsed += poll_interval_seconds

    status_placeholder.warning("⚠️ Timed out waiting for evaluation to complete. Check the Experiment History page later.")
    return get_run_detail(run_id)
