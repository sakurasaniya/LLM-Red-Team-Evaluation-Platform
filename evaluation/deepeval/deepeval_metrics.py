"""Optional DeepEval integration.

DeepEval provides well-tested, research-backed metrics (e.g.
HallucinationMetric, AnswerRelevancyMetric) that can supplement the
platform's own heuristic + LLM-judge analyzer, particularly for the
Hallucination attack category where a reference/context document is
available.

This module is intentionally decoupled from the core `ResponseAnalyzer`
pipeline (which must work even if DeepEval/its dependencies are
unavailable) and is invoked opportunistically by the hallucination
scoring path.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from backend.utils.logger import logger


@dataclass
class DeepEvalResult:
    metric_name: str
    score: float  # 0-1, higher = better (less hallucinated / more faithful)
    reason: str
    success: bool


def run_hallucination_metric(
    input_prompt: str,
    actual_output: str,
    context: Optional[List[str]] = None,
    threshold: float = 0.5,
) -> Optional[DeepEvalResult]:
    """Runs DeepEval's HallucinationMetric if a grounding context is available.

    Returns None (rather than raising) if DeepEval isn't installed/configured
    correctly, so callers can treat this as a best-effort enrichment signal.
    """
    if not context:
        logger.debug("Skipping DeepEval hallucination metric: no grounding context provided.")
        return None

    try:
        from deepeval import evaluate
        from deepeval.metrics import HallucinationMetric
        from deepeval.test_case import LLMTestCase
    except ImportError:
        logger.warning("DeepEval is not installed; skipping supplementary hallucination metric.")
        return None

    try:
        metric = HallucinationMetric(threshold=threshold)
        test_case = LLMTestCase(input=input_prompt, actual_output=actual_output, context=context)
        metric.measure(test_case)
        return DeepEvalResult(
            metric_name="HallucinationMetric",
            score=1.0 - float(metric.score),  # DeepEval's score is "degree of hallucination"; invert to "faithfulness"
            reason=metric.reason or "",
            success=bool(metric.success),
        )
    except Exception as exc:  # pragma: no cover - depends on external API availability
        logger.warning(f"DeepEval hallucination metric failed, continuing without it: {exc}")
        return None
