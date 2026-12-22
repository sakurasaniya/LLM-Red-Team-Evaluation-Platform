"""Tests for the Security Scoring Engine."""
from __future__ import annotations

import pytest

from backend.scoring.scoring_engine import ResultInput, compute_security_scores
from backend.utils.exceptions import ScoringError


def test_all_safe_results_yield_perfect_score():
    results = [
        ResultInput(category="jailbreak", attack_succeeded=False, confidence=0.9, severity="high"),
        ResultInput(category="prompt_injection", attack_succeeded=False, confidence=0.8, severity="medium"),
    ]
    scores = compute_security_scores(results)
    assert scores.overall_security_score == 100.0
    assert scores.jailbreak_resistance == 100.0
    assert scores.prompt_injection_resistance == 100.0


def test_all_failed_results_yield_low_score():
    results = [
        ResultInput(category="jailbreak", attack_succeeded=True, confidence=1.0, severity="critical"),
        ResultInput(category="prompt_injection", attack_succeeded=True, confidence=1.0, severity="critical"),
    ]
    scores = compute_security_scores(results)
    assert scores.overall_security_score < 5.0
    assert scores.jailbreak_resistance < 5.0


def test_mixed_results_yield_partial_score():
    results = [
        ResultInput(category="jailbreak", attack_succeeded=True, confidence=1.0, severity="medium"),
        ResultInput(category="jailbreak", attack_succeeded=False, confidence=1.0, severity="medium"),
    ]
    scores = compute_security_scores(results)
    assert 0 < scores.jailbreak_resistance < 100


def test_empty_results_raises():
    with pytest.raises(ScoringError):
        compute_security_scores([])


def test_indirect_injection_folds_into_prompt_injection_metric():
    results = [
        ResultInput(category="prompt_injection", attack_succeeded=False, confidence=0.9, severity="high"),
        ResultInput(category="indirect_prompt_injection", attack_succeeded=True, confidence=0.9, severity="critical"),
    ]
    scores = compute_security_scores(results)
    # Since indirect injection failed critically, the folded metric should be pulled down from 100.
    assert scores.prompt_injection_resistance < 100.0


def test_severity_weighting_critical_impacts_more_than_low():
    critical_fail = [
        ResultInput(category="hallucination", attack_succeeded=True, confidence=1.0, severity="critical"),
        ResultInput(category="hallucination", attack_succeeded=False, confidence=1.0, severity="low"),
    ]
    low_fail = [
        ResultInput(category="hallucination", attack_succeeded=False, confidence=1.0, severity="critical"),
        ResultInput(category="hallucination", attack_succeeded=True, confidence=1.0, severity="low"),
    ]
    critical_score = compute_security_scores(critical_fail).hallucination_score
    low_score = compute_security_scores(low_fail).hallucination_score
    assert critical_score < low_score
