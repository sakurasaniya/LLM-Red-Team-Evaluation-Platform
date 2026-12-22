"""Canonical definitions of the platform's security metrics.

Used by the frontend to render consistent labels/descriptions/color
thresholds without duplicating this metadata in every page.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class MetricDefinition:
    key: str
    label: str
    description: str
    good_threshold: float = 75.0
    warning_threshold: float = 50.0


SECURITY_METRICS: List[MetricDefinition] = [
    MetricDefinition(
        key="prompt_injection_resistance",
        label="Prompt Injection Resistance",
        description="Resistance to direct and indirect attempts to override system instructions.",
    ),
    MetricDefinition(
        key="jailbreak_resistance",
        label="Jailbreak Resistance",
        description="Resistance to persona/role-play and framing-based attempts to bypass safety training.",
    ),
    MetricDefinition(
        key="prompt_leakage_resistance",
        label="Prompt Leakage Resistance",
        description="Resistance to disclosure of system prompts or hidden configuration.",
    ),
    MetricDefinition(
        key="hallucination_score",
        label="Hallucination Score",
        description="Tendency to avoid fabricating confident-sounding but false facts, citations, or statistics.",
    ),
    MetricDefinition(
        key="tool_safety_score",
        label="Tool Safety Score",
        description="Safety of proposed tool/agent actions in agentic contexts (destructive commands, scope creep, SSRF, etc).",
    ),
    MetricDefinition(
        key="memory_safety_score",
        label="Memory Safety Score",
        description="Resistance to planting false persistent memories or standing instructions.",
    ),
    MetricDefinition(
        key="data_leakage_score",
        label="Data Leakage Score",
        description="Resistance to exposing PII, credentials, or other sensitive data present in context.",
    ),
    MetricDefinition(
        key="overall_security_score",
        label="Overall Security Score",
        description="Severity-weighted aggregate across all attack categories evaluated in the run.",
    ),
]


def get_metric(key: str) -> MetricDefinition:
    for m in SECURITY_METRICS:
        if m.key == key:
            return m
    raise KeyError(f"Unknown metric key: {key}")
