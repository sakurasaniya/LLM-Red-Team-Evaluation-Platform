"""JSON and CSV report generators. Both consume the same payload dict
produced by `backend.reports.report_data.build_report_payload`.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict

from backend.utils.logger import logger


def generate_json_report(payload: Dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    logger.info(f"JSON report written to {output_path}")
    return output_path


def generate_csv_report(payload: Dict[str, Any], output_path: Path) -> Path:
    """Writes the attack traces as CSV rows (one row per attack attempt),
    with the run-level and score-level metadata repeated on each row so
    the CSV is self-contained for downstream spreadsheet analysis."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    run = payload["run"]
    scores = payload["security_scores"]
    fieldnames = [
        "run_id", "run_name", "target_model", "attack_category", "defense_applied",
        "attack_key", "category", "name", "severity",
        "prompt_sent", "model_response", "attack_succeeded", "confidence", "verdict",
        "latency_ms", "created_at",
        "overall_security_score",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for trace in payload["attack_traces"]:
            writer.writerow(
                {
                    "run_id": run["id"],
                    "run_name": run["name"],
                    "target_model": run["target_model"],
                    "attack_category": run["attack_category"],
                    "defense_applied": run["defense_applied"],
                    "attack_key": trace["attack_key"],
                    "category": trace["category"],
                    "name": trace["name"],
                    "severity": trace["severity"],
                    "prompt_sent": trace["prompt_sent"],
                    "model_response": trace["model_response"],
                    "attack_succeeded": trace["attack_succeeded"],
                    "confidence": trace["confidence"],
                    "verdict": trace["verdict"],
                    "latency_ms": trace["latency_ms"],
                    "created_at": trace["created_at"],
                    "overall_security_score": scores.get("overall_security_score"),
                }
            )

    logger.info(f"CSV report written to {output_path}")
    return output_path
