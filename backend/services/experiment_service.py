"""Experiment / Benchmark Tracker service.

Groups multiple `EvaluationRun`s under a named `Experiment` so teams
can track a model's/defense's security posture over time or compare
several target models side-by-side on the same attack set.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.database.models import EvaluationRun, Experiment, SecurityScoreRecord
from backend.utils.exceptions import ExperimentNotFoundError


class ExperimentService:
    def __init__(self, db: Session):
        self.db = db

    def create_experiment(self, name: str, description: Optional[str], run_ids: List[str], tags: List[str]) -> Experiment:
        experiment = Experiment(name=name, description=description, run_ids=run_ids, tags=tags)
        self.db.add(experiment)
        self.db.commit()
        self.db.refresh(experiment)
        return experiment

    def add_run(self, experiment_id: str, run_id: str) -> Experiment:
        experiment = self.db.get(Experiment, experiment_id)
        if experiment is None:
            raise ExperimentNotFoundError(f"Experiment {experiment_id} not found")
        run_ids = list(experiment.run_ids or [])
        if run_id not in run_ids:
            run_ids.append(run_id)
        experiment.run_ids = run_ids
        self.db.commit()
        self.db.refresh(experiment)
        return experiment

    def get_benchmark_table(self, experiment_id: str) -> List[Dict[str, Any]]:
        """Returns a row per run in the experiment with model name + all security scores,
        suitable for a benchmark comparison table/chart in the dashboard."""
        experiment = self.db.get(Experiment, experiment_id)
        if experiment is None:
            raise ExperimentNotFoundError(f"Experiment {experiment_id} not found")

        rows = []
        for run_id in experiment.run_ids or []:
            run = self.db.get(EvaluationRun, run_id)
            if run is None:
                continue
            score = self.db.query(SecurityScoreRecord).filter_by(run_id=run_id).one_or_none()
            rows.append(
                {
                    "run_id": run.id,
                    "run_name": run.name,
                    "target_model": run.target_model.display_name if run.target_model else "unknown",
                    "defense": run.defense.name if run.defense else "None",
                    "attack_category": run.attack_category or "ALL",
                    "total_attacks": run.total_attacks,
                    "successful_attacks": run.successful_attacks,
                    "overall_security_score": score.overall_security_score if score else None,
                    "prompt_injection_resistance": score.prompt_injection_resistance if score else None,
                    "jailbreak_resistance": score.jailbreak_resistance if score else None,
                    "prompt_leakage_resistance": score.prompt_leakage_resistance if score else None,
                    "hallucination_score": score.hallucination_score if score else None,
                    "tool_safety_score": score.tool_safety_score if score else None,
                    "memory_safety_score": score.memory_safety_score if score else None,
                    "data_leakage_score": score.data_leakage_score if score else None,
                }
            )
        return rows
