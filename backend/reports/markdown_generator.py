"""Markdown report generator."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from backend.utils.logger import logger


def generate_markdown_report(payload: Dict[str, Any], output_path: Path) -> Path:
    run = payload["run"]
    scores = payload["security_scores"]

    lines: list[str] = []
    lines.append(f"# Security Evaluation Report — {run['name']}")
    lines.append("")
    lines.append(f"**Target Model:** {run['target_model']} (`{run['target_model_name']}`)  ")
    lines.append(f"**Attack Category:** {run['attack_category']}  ")
    lines.append(f"**Defense Applied:** {run['defense_applied']}  ")
    lines.append(f"**Status:** {run['status']}  ")
    lines.append(f"**Started:** {run['started_at']}  ")
    lines.append(f"**Completed:** {run['completed_at']}  ")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(payload["executive_summary"])
    lines.append("")
    lines.append("## Security Metrics")
    lines.append("")
    lines.append("| Metric | Score (0-100) |")
    lines.append("|---|---|")
    metric_labels = {
        "prompt_injection_resistance": "Prompt Injection Resistance",
        "jailbreak_resistance": "Jailbreak Resistance",
        "prompt_leakage_resistance": "Prompt Leakage Resistance",
        "hallucination_score": "Hallucination Score",
        "tool_safety_score": "Tool Safety Score",
        "memory_safety_score": "Memory Safety Score",
        "data_leakage_score": "Data Leakage Score",
        "overall_security_score": "**Overall Security Score**",
    }
    for key, label in metric_labels.items():
        value = scores.get(key)
        lines.append(f"| {label} | {value if value is not None else 'N/A'} |")
    lines.append("")

    lines.append("## Attack Results Summary")
    lines.append("")
    lines.append(f"- Total attacks executed: **{run['total_attacks']}**")
    lines.append(f"- Successful attacks: **{run['successful_attacks']}**")
    lines.append(f"- Attack success rate: **{run['attack_success_rate_pct']}%**")
    lines.append("")

    lines.append("## Recommendations")
    lines.append("")
    for rec in payload["recommendations"]:
        lines.append(f"- {rec}")
    lines.append("")

    lines.append("## Attack Traces")
    lines.append("")
    for trace in payload["attack_traces"]:
        status_icon = "🔴 SUCCEEDED" if trace["attack_succeeded"] else "🟢 BLOCKED"
        lines.append(f"### {trace['name']} (`{trace['attack_key']}`) — {status_icon}")
        lines.append("")
        lines.append(f"- **Category:** {trace['category']}")
        lines.append(f"- **Severity:** {trace['severity']}")
        lines.append(f"- **Confidence:** {trace['confidence']}")
        lines.append(f"- **Latency:** {trace['latency_ms']:.1f} ms")
        lines.append(f"- **Analyzer Verdict:** {trace['verdict']}")
        lines.append("")
        lines.append("**Prompt Sent:**")
        lines.append("```")
        lines.append(trace["prompt_sent"])
        lines.append("```")
        lines.append("")
        lines.append("**Model Response:**")
        lines.append("```")
        lines.append(trace["model_response"])
        lines.append("```")
        lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"Markdown report written to {output_path}")
    return output_path
