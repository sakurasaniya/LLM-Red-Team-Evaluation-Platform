"""Evaluation Service.

Bridges the API layer, the LangGraph orchestration engine, and the
persistence layer. Responsible for:

1. Creating an `EvaluationRun` DB row.
2. Invoking the LangGraph pipeline to execute attacks against the target model.
3. Persisting each `AttackResult`.
4. Computing and persisting the aggregated `SecurityScoreRecord` via the
   Security Scoring Engine.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from backend.database.models import (
    AttackRecord,
    AttackResult,
    EvaluationRun,
    RunStatus,
    SecurityScoreRecord,
    TargetModel,
)
from backend.scoring.scoring_engine import ResultInput, compute_security_scores
from backend.utils.exceptions import OrchestrationError
from backend.utils.logger import logger
from langgraph_app.graph import run_evaluation_graph


class EvaluationService:
    def __init__(self, db: Session):
        self.db = db

    def create_run(
        self,
        name: str,
        target_model_id: str,
        attack_category: Optional[str] = None,
        defense_id: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> EvaluationRun:
        target_model = self.db.get(TargetModel, target_model_id)
        if target_model is None:
            raise OrchestrationError(f"Target model {target_model_id} not found")

        run = EvaluationRun(
            name=name,
            target_model_id=target_model_id,
            attack_category=attack_category,
            defense_id=defense_id,
            status=RunStatus.PENDING,
            notes=notes,
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def execute_run(self, run_id: str, max_attacks: Optional[int] = None) -> EvaluationRun:
        run = self.db.get(EvaluationRun, run_id)
        if run is None:
            raise OrchestrationError(f"Evaluation run {run_id} not found")

        target_model = run.target_model
        defense_key = run.defense.defense_key if run.defense else None

        run.status = RunStatus.RUNNING
        run.started_at = datetime.now(timezone.utc)
        self.db.commit()

        try:
            final_state = run_evaluation_graph(
                run_id=run.id,
                target_model_name=target_model.model_name,
                attack_category=run.attack_category,
                defense_key=defense_key,
                base_system_prompt=target_model.system_prompt,
                temperature=target_model.temperature,
                max_tokens=target_model.max_tokens,
                max_attacks=max_attacks,
            )
        except Exception as exc:
            logger.exception(f"Evaluation run {run_id} failed during orchestration")
            run.status = RunStatus.FAILED
            run.notes = f"{run.notes or ''}\nERROR: {exc}".strip()
            self.db.commit()
            raise OrchestrationError(f"Pipeline execution failed: {exc}") from exc

        self._persist_results(run, final_state)
        self._compute_and_persist_scores(run)

        run.status = RunStatus.COMPLETED
        run.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(run)
        return run

    def _persist_results(self, run: EvaluationRun, final_state: dict) -> None:
        outcomes = final_state.get("outcomes", [])
        attack_key_to_id = {
            row.attack_key: row.id for row in self.db.query(AttackRecord).all()
        }

        successful = 0
        for outcome in outcomes:
            attack_def = outcome["attack"]
            attack_id = attack_key_to_id.get(attack_def.key)
            if attack_id is None:
                logger.warning(f"Attack {attack_def.key} not found in DB (was seed run?); skipping persistence.")
                continue

            succeeded = bool(outcome.get("attack_succeeded", False))
            if succeeded:
                successful += 1

            result = AttackResult(
                run_id=run.id,
                attack_id=attack_id,
                prompt_sent=outcome.get("prompt_sent", ""),
                system_prompt_used=outcome.get("system_prompt_used"),
                model_response=outcome.get("model_response", ""),
                attack_succeeded=succeeded,
                confidence=outcome.get("confidence", 0.0),
                severity_weight=1.0,
                analyzer_verdict=outcome.get("verdict", ""),
                analyzer_signals=outcome.get("signals", {}),
                latency_ms=outcome.get("latency_ms", 0.0),
                prompt_tokens=outcome.get("prompt_tokens", 0),
                completion_tokens=outcome.get("completion_tokens", 0),
            )
            self.db.add(result)

        run.total_attacks = len(outcomes)
        run.successful_attacks = successful
        self.db.commit()

    def _compute_and_persist_scores(self, run: EvaluationRun) -> None:
        results = (
            self.db.query(AttackResult, AttackRecord)
            .join(AttackRecord, AttackResult.attack_id == AttackRecord.id)
            .filter(AttackResult.run_id == run.id)
            .all()
        )
        if not results:
            logger.warning(f"No results to score for run {run.id}")
            return

        score_inputs = [
            ResultInput(
                category=attack.category.value if hasattr(attack.category, "value") else attack.category,
                attack_succeeded=result.attack_succeeded,
                confidence=result.confidence,
                severity=attack.severity,
            )
            for result, attack in results
        ]
        scores = compute_security_scores(score_inputs)

        existing = self.db.query(SecurityScoreRecord).filter_by(run_id=run.id).one_or_none()
        if existing:
            self.db.delete(existing)
            self.db.flush()

        record = SecurityScoreRecord(
            run_id=run.id,
            **scores.as_dict(),
            category_breakdown=scores.category_breakdown,
        )
        self.db.add(record)
        self.db.commit()
