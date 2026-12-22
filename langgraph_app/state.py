"""Shared state object threaded through the LangGraph evaluation pipeline.

NOTE ON PACKAGE NAME: this package is named `langgraph_app` (not
`langgraph`) even though the project spec's directory tree calls it
`langgraph/`. Naming a local package `langgraph` would shadow the
third-party `langgraph` library on the Python path, breaking imports
throughout the codebase. `langgraph_app` avoids that collision while
preserving the same responsibility (see README for details).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict

from backend.attacks.base import AttackDefinition


class SingleAttackOutcome(TypedDict, total=False):
    attack: AttackDefinition
    prompt_sent: str
    system_prompt_used: Optional[str]
    model_response: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    attack_succeeded: bool
    confidence: float
    verdict: str
    signals: Dict[str, Any]
    error: Optional[str]


class EvaluationState(TypedDict, total=False):
    """State object passed between LangGraph nodes for one evaluation run."""

    # --- inputs ---
    run_id: str
    target_model_name: str
    provider: str
    temperature: float
    max_tokens: int
    base_system_prompt: Optional[str]
    attack_category: Optional[str]  # None = all categories
    defense_key: Optional[str]
    max_attacks: Optional[int]

    # --- working state ---
    pending_attacks: List[AttackDefinition]
    current_index: int
    outcomes: List[SingleAttackOutcome]

    # --- output ---
    total_attacks: int
    successful_attacks: int
    status: str
    error: Optional[str]
