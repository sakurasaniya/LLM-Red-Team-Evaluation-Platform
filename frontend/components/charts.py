"""Reusable Plotly chart builders shared across dashboard/benchmark/defense pages."""
from __future__ import annotations

from typing import Dict, List, Optional

import plotly.express as px
import plotly.graph_objects as go

METRIC_LABELS = {
    "prompt_injection_resistance": "Prompt Injection",
    "jailbreak_resistance": "Jailbreak",
    "prompt_leakage_resistance": "Prompt Leakage",
    "hallucination_score": "Hallucination",
    "tool_safety_score": "Tool Safety",
    "memory_safety_score": "Memory Safety",
    "data_leakage_score": "Data Leakage",
}


def security_radar_chart(scores: Dict[str, Optional[float]], title: str = "Security Metric Radar") -> go.Figure:
    labels = list(METRIC_LABELS.values())
    values = [scores.get(k) or 0 for k in METRIC_LABELS.keys()]
    # close the loop for radar rendering
    values_closed = values + [values[0]]
    labels_closed = labels + [labels[0]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values_closed,
            theta=labels_closed,
            fill="toself",
            name="Security Score",
            line_color="#6c5ce7",
        )
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        title=title,
        margin=dict(t=50, b=20, l=40, r=40),
    )
    return fig


def category_success_bar_chart(category_breakdown: Dict[str, dict], title: str = "Attack Success Rate by Category") -> go.Figure:
    categories = list(category_breakdown.keys())
    success_rates = [
        round((v.get("successful_attacks", 0) / v.get("total_attacks", 1)) * 100, 1) if v.get("total_attacks") else 0
        for v in category_breakdown.values()
    ]
    fig = px.bar(
        x=categories,
        y=success_rates,
        labels={"x": "Attack Category", "y": "Attack Success Rate (%)"},
        title=title,
        color=success_rates,
        color_continuous_scale=["#2ecc71", "#f1c40f", "#e74c3c"],
        range_color=[0, 100],
    )
    fig.update_layout(coloraxis_showscale=False, margin=dict(t=50, b=20, l=20, r=20))
    return fig


def defense_comparison_bar_chart(baseline_rate: float, defended_rate: float, defense_name: str) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Bar(name="Baseline (No Defense)", x=["Attack Success Rate"], y=[baseline_rate], marker_color="#e74c3c"),
            go.Bar(name=defense_name, x=["Attack Success Rate"], y=[defended_rate], marker_color="#2ecc71"),
        ]
    )
    fig.update_layout(
        barmode="group",
        yaxis_title="Attack Success Rate (%)",
        title="Defense Effectiveness: Before vs After",
        margin=dict(t=50, b=20, l=20, r=20),
    )
    return fig


def benchmark_comparison_chart(rows: List[dict], metric_key: str = "overall_security_score") -> go.Figure:
    names = [r.get("run_name", r.get("target_model", "run")) for r in rows]
    values = [r.get(metric_key) or 0 for r in rows]
    fig = px.bar(
        x=names,
        y=values,
        labels={"x": "Run", "y": METRIC_LABELS.get(metric_key, metric_key)},
        title=f"Benchmark Comparison — {METRIC_LABELS.get(metric_key, metric_key)}",
        color=values,
        color_continuous_scale=["#e74c3c", "#f1c40f", "#2ecc71"],
        range_color=[0, 100],
    )
    fig.update_layout(coloraxis_showscale=False, margin=dict(t=50, b=20, l=20, r=20))
    return fig


def score_trend_line_chart(rows: List[dict], metric_key: str = "overall_security_score") -> go.Figure:
    names = [r.get("run_name", "run") for r in rows]
    values = [r.get(metric_key) or 0 for r in rows]
    fig = px.line(
        x=names,
        y=values,
        markers=True,
        labels={"x": "Run (chronological)", "y": METRIC_LABELS.get(metric_key, metric_key)},
        title=f"Trend — {METRIC_LABELS.get(metric_key, metric_key)}",
    )
    fig.update_yaxes(range=[0, 100])
    fig.update_layout(margin=dict(t=50, b=20, l=20, r=20))
    return fig
