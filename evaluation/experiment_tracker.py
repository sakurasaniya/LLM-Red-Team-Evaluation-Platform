"""Small CLI utility for listing/inspecting experiments from the terminal
without going through the Streamlit dashboard. Complements
`backend.services.experiment_service.ExperimentService`.

Usage:
    python -m evaluation.experiment_tracker list
    python -m evaluation.experiment_tracker show <experiment_id>
"""
from __future__ import annotations

import argparse
import sys

from backend.database.db import session_scope
from backend.database.models import Experiment
from backend.services.experiment_service import ExperimentService


def list_experiments() -> None:
    with session_scope() as db:
        experiments = db.query(Experiment).order_by(Experiment.created_at.desc()).all()
        if not experiments:
            print("No experiments found.")
            return
        for e in experiments:
            print(f"{e.id}  |  {e.name}  |  {len(e.run_ids or [])} run(s)  |  {e.created_at}")


def show_experiment(experiment_id: str) -> None:
    with session_scope() as db:
        service = ExperimentService(db)
        rows = service.get_benchmark_table(experiment_id)
        if not rows:
            print("No runs found for this experiment.")
            return
        for r in rows:
            print(
                f"{r['target_model']:30s} | category={r['attack_category']:25s} | "
                f"defense={r['defense']:25s} | overall={r['overall_security_score']}"
            )


def main():
    parser = argparse.ArgumentParser(description="Inspect experiments/benchmarks from the CLI.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    show_parser = sub.add_parser("show")
    show_parser.add_argument("experiment_id")

    args = parser.parse_args()
    if args.command == "list":
        list_experiments()
    elif args.command == "show":
        show_experiment(args.experiment_id)
    else:  # pragma: no cover
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
