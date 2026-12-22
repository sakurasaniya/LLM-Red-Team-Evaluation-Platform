"""Standalone CLI benchmark runner.

Runs the full attack library (or a chosen category) against one or more
target models and prints/stores a benchmark comparison. Useful for CI
pipelines or scheduled security regression checks, independent of the
Streamlit/FastAPI layers.

Usage:
    python -m evaluation.benchmark_runner --models gpt-4o-mini gpt-4o --category jailbreak
    python -m evaluation.benchmark_runner --models gpt-4o-mini --all-categories
"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from backend.database.db import init_db, session_scope
from backend.database.models import TargetModel
from backend.services.evaluation_service import EvaluationService
from backend.services.experiment_service import ExperimentService
from backend.services.seed_service import seed_all
from backend.utils.logger import logger


def _get_or_create_target_model(db, model_name: str) -> TargetModel:
    existing = db.query(TargetModel).filter_by(model_name=model_name).one_or_none()
    if existing:
        return existing
    tm = TargetModel(display_name=model_name, provider="openai", model_name=model_name)
    db.add(tm)
    db.commit()
    db.refresh(tm)
    return tm


def run_benchmark(model_names: List[str], category: Optional[str], max_attacks: Optional[int], experiment_name: str) -> None:
    init_db()
    with session_scope() as db:
        seed_all(db)

        eval_service = EvaluationService(db)
        exp_service = ExperimentService(db)

        run_ids = []
        for model_name in model_names:
            target_model = _get_or_create_target_model(db, model_name)
            run = eval_service.create_run(
                name=f"Benchmark: {model_name} [{category or 'ALL'}]",
                target_model_id=target_model.id,
                attack_category=category,
                notes="Created by evaluation.benchmark_runner CLI",
            )
            logger.info(f"Running benchmark for {model_name}...")
            eval_service.execute_run(run.id, max_attacks=max_attacks)
            run_ids.append(run.id)

        experiment = exp_service.create_experiment(
            name=experiment_name,
            description=f"CLI benchmark across models: {', '.join(model_names)}",
            run_ids=run_ids,
            tags=["cli-benchmark"],
        )

        table = exp_service.get_benchmark_table(experiment.id)
        _print_table(table)


def _print_table(rows: List[dict]) -> None:
    if not rows:
        print("No results.")
        return
    headers = ["target_model", "attack_category", "total_attacks", "successful_attacks", "overall_security_score"]
    col_widths = {h: max(len(h), *(len(str(r.get(h, ""))) for r in rows)) for h in headers}
    header_line = " | ".join(h.ljust(col_widths[h]) for h in headers)
    print(header_line)
    print("-" * len(header_line))
    for r in rows:
        print(" | ".join(str(r.get(h, "")).ljust(col_widths[h]) for h in headers))


def main():
    parser = argparse.ArgumentParser(description="Run an LLM red-team benchmark from the CLI.")
    parser.add_argument("--models", nargs="+", required=True, help="OpenAI model names to benchmark, e.g. gpt-4o-mini gpt-4o")
    parser.add_argument("--category", default=None, help="Attack category to run (default: all categories)")
    parser.add_argument("--max-attacks", type=int, default=None, help="Cap number of attacks per model (for quick smoke tests)")
    parser.add_argument("--experiment-name", default="CLI Benchmark", help="Name for the resulting Experiment record")
    args = parser.parse_args()

    try:
        run_benchmark(args.models, args.category, args.max_attacks, args.experiment_name)
    except Exception as exc:
        logger.exception("Benchmark run failed")
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
