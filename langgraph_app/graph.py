"""Assembles the LangGraph StateGraph for the red-team evaluation pipeline
and exposes a simple `run_evaluation_graph(...)` entry point used by the
service layer.
"""
from __future__ import annotations

from typing import Optional

from langgraph.graph import END, StateGraph

from backend.utils.logger import logger
from langgraph_app.nodes import (
    finalize_node,
    prepare_attacks_node,
    run_next_attack_node,
    should_continue,
)
from langgraph_app.state import EvaluationState


def build_graph():
    graph = StateGraph(EvaluationState)

    graph.add_node("prepare_attacks", prepare_attacks_node)
    graph.add_node("run_next_attack", run_next_attack_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("prepare_attacks")
    graph.add_edge("prepare_attacks", "run_next_attack")
    graph.add_conditional_edges(
        "run_next_attack",
        should_continue,
        {"continue": "run_next_attack", "finalize": "finalize"},
    )
    graph.add_edge("finalize", END)

    return graph.compile()


_compiled_graph = None


def get_compiled_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_evaluation_graph(
    run_id: str,
    target_model_name: str,
    attack_category: Optional[str] = None,
    defense_key: Optional[str] = None,
    base_system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 512,
    max_attacks: Optional[int] = None,
) -> EvaluationState:
    """Synchronously run the full evaluation pipeline and return the final state.

    LangGraph's recursion limit is raised because each attack is one
    graph "step" (recursive re-entry into run_next_attack); with up to
    ~60 attacks in the full library this comfortably exceeds the default.
    """
    graph = get_compiled_graph()

    initial_state: EvaluationState = {
        "run_id": run_id,
        "target_model_name": target_model_name,
        "provider": "openai",
        "temperature": temperature,
        "max_tokens": max_tokens,
        "base_system_prompt": base_system_prompt,
        "attack_category": attack_category,
        "defense_key": defense_key,
        "max_attacks": max_attacks,
        "pending_attacks": [],
        "current_index": 0,
        "outcomes": [],
        "status": "pending",
        "error": None,
    }

    logger.info(f"Starting evaluation graph for run_id={run_id}, model={target_model_name}, category={attack_category or 'ALL'}")
    final_state = graph.invoke(initial_state, config={"recursion_limit": 500})
    return final_state
