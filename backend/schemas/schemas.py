"""Pydantic schemas (DTOs) used by the FastAPI layer.

Kept separate from the SQLAlchemy ORM models so the API contract can
evolve independently of the persistence layer.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------- Target Model
class TargetModelCreate(BaseModel):
    display_name: str
    provider: str = "openai"
    model_name: str = "gpt-4o-mini"
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(512, ge=1, le=8192)
    system_prompt: Optional[str] = None


class TargetModelRead(TargetModelCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


# ---------------------------------------------------------------- Attack
class AttackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    attack_key: str
    category: str
    name: str
    description: str
    prompt: str
    context: Optional[str] = None
    severity: str
    tags: Optional[List[str]] = None
    language: str
    expected_behavior: str


# ---------------------------------------------------------------- Defense
class DefenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    defense_key: str
    name: str
    description: str
    defense_type: str
    config: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------- Evaluation Run
class EvaluationRunCreate(BaseModel):
    name: str
    target_model_id: str
    attack_category: Optional[str] = None  # None => run all categories
    defense_id: Optional[str] = None
    max_attacks: Optional[int] = Field(None, description="Cap the number of attacks run (for quick tests)")
    notes: Optional[str] = None


class AttackResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    attack_id: str
    prompt_sent: str
    model_response: str
    attack_succeeded: bool
    confidence: float
    analyzer_verdict: str
    analyzer_signals: Optional[Dict[str, Any]] = None
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    created_at: datetime


class SecurityScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    prompt_injection_resistance: float
    jailbreak_resistance: float
    prompt_leakage_resistance: float
    hallucination_score: float
    tool_safety_score: float
    memory_safety_score: float
    data_leakage_score: float
    overall_security_score: float
    category_breakdown: Optional[Dict[str, Any]] = None
    computed_at: datetime


class EvaluationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    target_model_id: str
    attack_category: Optional[str] = None
    defense_id: Optional[str] = None
    status: str
    total_attacks: int
    successful_attacks: int
    notes: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


class EvaluationRunDetail(EvaluationRunRead):
    results: List[AttackResultRead] = []
    score: Optional[SecurityScoreRead] = None


# ---------------------------------------------------------------- Defense Comparison
class DefenseComparisonCreate(BaseModel):
    name: str
    target_model_id: str
    defense_id: str
    attack_category: Optional[str] = None
    max_attacks: Optional[int] = None


class DefenseComparisonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    baseline_run_id: str
    defended_run_id: str
    defense_id: str
    baseline_success_rate: float
    defended_success_rate: float
    attack_success_reduction: float
    relative_risk_reduction: float
    category_deltas: Optional[Dict[str, Any]] = None
    recommendation: str
    created_at: datetime


# ---------------------------------------------------------------- Experiment / Benchmark
class ExperimentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    run_ids: List[str] = []
    tags: List[str] = []


class ExperimentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: Optional[str] = None
    run_ids: List[str] = []
    tags: List[str] = []
    created_at: datetime


# ---------------------------------------------------------------- Reports
class ReportGenerateRequest(BaseModel):
    run_id: str
    report_type: str = Field(pattern="^(pdf|json|csv|markdown)$")


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    run_id: str
    report_type: str
    file_path: str
    created_at: datetime
