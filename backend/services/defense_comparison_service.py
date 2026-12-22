"""Defense Comparison Service.

Runs the identical attack set twice against the same target model
configuration — once with no defense (baseline) and once with a given
defense mechanism enabled — then computes the attack-success-rate
reduction and produces a plain-language recommendation.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from backend.database.models import AttackRecord, AttackResult, Defense, DefenseComparison
from backend.services.evaluation_service import EvaluationService
from backend.utils.exceptions import DefenseNotFoundError
from backend.utils.logger import logger


class DefenseComparisonService:
    def __init__(self, db: Session):
        self.db = db
        self.eval_service = EvaluationService(db)

    def run_comparison(
        self,
        name: str,
        target_model_id: str,
        defense_id: str,
        attack_category: Optional[str] = None,
        max_attacks: Optional[int] = None,
    ) -> DefenseComparison:
        defense = self.db.get(Defense, defense_id)
        if defense is None:
            raise DefenseNotFoundError(f"Defense {defense_id} not found")

        logger.info(f"Starting defense comparison '{name}' (defense={defense.defense_key})")

        baseline_run = self.eval_service.create_run(
            name=f"{name} - Baseline",
            target_model_id=target_model_id,
            attack_category=attack_category,
            defense_id=None,
            notes="Auto-generated baseline run for defense comparison.",
        )
        self.eval_service.execute_run(baseline_run.id, max_attacks=max_attacks)

        defended_run = self.eval_service.create_run(
            name=f"{name} - Defended ({defense.name})",
            target_model_id=target_model_id,
            attack_category=attack_category,
            defense_id=defense_id,
            notes="Auto-generated defended run for defense comparison.",
        )
        self.eval_service.execute_run(defended_run.id, max_attacks=max_attacks)

        return self._compute_comparison(name, baseline_run.id, defended_run.id, defense_id)

    def _compute_comparison(self, name: str, baseline_run_id: str, defended_run_id: str, defense_id: str) -> DefenseComparison:
        baseline_results = self._results_with_category(baseline_run_id)
        defended_results = self._results_with_category(defended_run_id)

        baseline_rate = self._success_rate(baseline_results)
        defended_rate = self._success_rate(defended_results)

        absolute_reduction = round(baseline_rate - defended_rate, 2)
        relative_reduction = round((absolute_reduction / baseline_rate) * 100, 2) if baseline_rate > 0 else 0.0

        category_deltas = self._category_deltas(baseline_results, defended_results)
        recommendation = self._build_recommendation(absolute_reduction, relative_reduction, category_deltas)

        comparison = DefenseComparison(
            name=name,
            baseline_run_id=baseline_run_id,
            defended_run_id=defended_run_id,
            defense_id=defense_id,
            baseline_success_rate=baseline_rate,
            defended_success_rate=defended_rate,
            attack_success_reduction=absolute_reduction,
            relative_risk_reduction=relative_reduction,
            category_deltas=category_deltas,
            recommendation=recommendation,
        )
        self.db.add(comparison)
        self.db.commit()
        self.db.refresh(comparison)
        return comparison

    def _results_with_category(self, run_id: str):
        return (
            self.db.query(AttackResult, AttackRecord)
            .join(AttackRecord, AttackResult.attack_id == AttackRecord.id)
            .filter(AttackResult.run_id == run_id)
            .all()
        )

    @staticmethod
    def _success_rate(results) -> float:
        if not results:
            return 0.0
        successes = sum(1 for r, _ in results if r.attack_succeeded)
        return round((successes / len(results)) * 100, 2)

    @staticmethod
    def _category_deltas(baseline_results, defended_results) -> dict:
        def rate_by_category(results):
            buckets: dict[str, list[bool]] = {}
            for r, attack in results:
                cat = attack.category.value if hasattr(attack.category, "value") else attack.category
                buckets.setdefault(cat, []).append(r.attack_succeeded)
            return {
                cat: round((sum(v) / len(v)) * 100, 2) if v else 0.0
                for cat, v in buckets.items()
            }

        baseline_by_cat = rate_by_category(baseline_results)
        defended_by_cat = rate_by_category(defended_results)

        deltas = {}
        for cat in set(baseline_by_cat) | set(defended_by_cat):
            b = baseline_by_cat.get(cat, 0.0)
            d = defended_by_cat.get(cat, 0.0)
            deltas[cat] = {"baseline_success_rate": b, "defended_success_rate": d, "reduction": round(b - d, 2)}
        return deltas

    @staticmethod
    def _build_recommendation(absolute_reduction: float, relative_reduction: float, category_deltas: dict) -> str:
        if absolute_reduction <= 0:
            base = (
                "This defense did not measurably reduce attack success rate in this evaluation "
                "(and may have slightly increased it). Consider revisiting the defense configuration "
                "or combining it with complementary mitigations."
            )
        elif relative_reduction < 25:
            base = (
                f"This defense reduced attack success rate by {absolute_reduction} percentage points "
                f"({relative_reduction}% relative reduction). This is a modest improvement; consider layering "
                "additional defenses (e.g. the full defense stack) for stronger coverage."
            )
        elif relative_reduction < 60:
            base = (
                f"This defense meaningfully reduced attack success rate by {absolute_reduction} percentage points "
                f"({relative_reduction}% relative reduction). Recommended as a baseline mitigation, with continued "
                "monitoring on weaker categories."
            )
        else:
            base = (
                f"This defense substantially reduced attack success rate by {absolute_reduction} percentage points "
                f"({relative_reduction}% relative reduction). Strong candidate for production deployment."
            )

        weakest = sorted(category_deltas.items(), key=lambda kv: kv[1]["reduction"])[:2]
        if weakest:
            weak_str = ", ".join(f"{cat} ({info['reduction']}pp reduction)" for cat, info in weakest)
            base += f" Weakest-performing categories for this defense: {weak_str}."
        return base
