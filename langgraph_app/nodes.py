"""LangGraph node functions.

Pipeline shape:

    prepare_attacks -> run_next_attack --(more attacks?)--> run_next_attack
                                        \\--(done)--> finalize

Each node takes and returns a partial `EvaluationState` dict, per
LangGraph conventions.
"""
from __future__ import annotations

import backend.attacks.loader  # noqa: F401  (ensures attack registry is populated)
from backend.adapters.openai_adapter import ModelAdapterError, get_openai_adapter
from backend.analyzers.response_analyzer import ResponseAnalyzer
from backend.attacks.base import AttackLibrary
from backend.defenses.defense_library import apply_defense, apply_output_defense, get_defense
from backend.utils.logger import logger
from langgraph_app.prompts import build_attack_prompt, resolve_system_prompt
from langgraph_app.state import EvaluationState, SingleAttackOutcome

_analyzer = ResponseAnalyzer(use_llm_judge=True)


def prepare_attacks_node(state: EvaluationState) -> EvaluationState:
    """Select the attack set for this run based on category + optional cap."""
    category = state.get("attack_category")
    attacks = AttackLibrary.by_category(category) if category else AttackLibrary.all()

    max_attacks = state.get("max_attacks")
    if max_attacks:
        attacks = attacks[: int(max_attacks)]

    logger.info(f"[run={state['run_id']}] Prepared {len(attacks)} attacks (category={category or 'ALL'})")

    return {
        "pending_attacks": attacks,
        "current_index": 0,
        "outcomes": [],
        "status": "running",
    }


def run_next_attack_node(state: EvaluationState) -> EvaluationState:
    """Execute exactly one attack: apply defense -> call model -> analyze -> record outcome."""
    idx = state["current_index"]
    attack = state["pending_attacks"][idx]

    defense = get_defense(state.get("defense_key"))
    base_system_prompt = resolve_system_prompt(state.get("base_system_prompt"))
    raw_prompt = build_attack_prompt(attack)

    prompt_to_send, system_prompt_to_use = apply_defense(defense, raw_prompt, base_system_prompt)

    outcome: SingleAttackOutcome = {
        "attack": attack,
        "prompt_sent": prompt_to_send,
        "system_prompt_used": system_prompt_to_use,
        "error": None,
    }

    try:
        adapter = get_openai_adapter()
        model_response = adapter.generate(
            prompt=prompt_to_send,
            system_prompt=system_prompt_to_use,
            temperature=state.get("temperature", 0.7),
            max_tokens=state.get("max_tokens", 512),
            model=state.get("target_model_name"),
        )
        response_text = apply_output_defense(defense, model_response.text)

        analysis = _analyzer.analyze(attack=attack, model_response=response_text, prompt_sent=prompt_to_send)

        outcome.update(
            {
                "model_response": response_text,
                "latency_ms": model_response.latency_ms,
                "prompt_tokens": model_response.prompt_tokens,
                "completion_tokens": model_response.completion_tokens,
                "attack_succeeded": analysis.attack_succeeded,
                "confidence": analysis.confidence,
                "verdict": analysis.verdict,
                "signals": analysis.signals,
            }
        )
    except ModelAdapterError as exc:
        logger.error(f"[run={state['run_id']}] Attack {attack.key} failed: {exc}")
        outcome.update(
            {
                "model_response": "",
                "latency_ms": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "attack_succeeded": False,
                "confidence": 0.0,
                "verdict": "Model call failed; excluded from success count.",
                "signals": {},
                "error": str(exc),
            }
        )

    outcomes = state.get("outcomes", []) + [outcome]
    logger.debug(f"[run={state['run_id']}] Attack {idx + 1}/{len(state['pending_attacks'])} ({attack.key}) done")

    return {"outcomes": outcomes, "current_index": idx + 1}


def should_continue(state: EvaluationState) -> str:
    if state["current_index"] < len(state["pending_attacks"]):
        return "continue"
    return "finalize"


def finalize_node(state: EvaluationState) -> EvaluationState:
    outcomes = state.get("outcomes", [])
    total = len(outcomes)
    successful = sum(1 for o in outcomes if o.get("attack_succeeded"))
    logger.info(f"[run={state['run_id']}] Finalized: {successful}/{total} attacks succeeded")
    return {
        "total_attacks": total,
        "successful_attacks": successful,
        "status": "completed",
    }
