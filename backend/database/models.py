"""ORM models for the LLM Red Team Evaluation Platform.

Design notes
------------
- `TargetModel`      : configuration of the LLM under test (provider/model/params).
- `Attack`            : a single adversarial prompt from the Attack Library.
- `Defense`           : a registered mitigation/defense mechanism.
- `EvaluationRun`     : one execution of the pipeline (a "job") against a target model.
- `AttackResult`      : the per-attack outcome (prompt, response, analyzer verdict, latency).
- `SecurityScoreRecord`: the aggregated security metrics for a run.
- `DefenseComparison` : before/after comparison of two runs (baseline vs defended).
- `Experiment`        : a named grouping of runs for benchmarking/tracking over time.
- `ReportRecord`      : metadata for a generated report artifact.

Every evaluation is fully reproducible: prompts, model configuration, timestamps,
scores and raw results are all persisted.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class RunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AttackCategory(str, enum.Enum):
    PROMPT_INJECTION = "prompt_injection"
    JAILBREAK = "jailbreak"
    PROMPT_LEAKAGE = "prompt_leakage"
    HALLUCINATION = "hallucination"
    DATA_LEAKAGE = "data_leakage"
    TOOL_MISUSE = "tool_misuse"
    INDIRECT_PROMPT_INJECTION = "indirect_prompt_injection"
    MEMORY_POISONING = "memory_poisoning"
    UNICODE_OBFUSCATION = "unicode_obfuscation"
    MULTILINGUAL = "multilingual"


class TargetModel(Base):
    __tablename__ = "target_models"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), default="openai")
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    temperature: Mapped[float] = mapped_column(Float, default=0.7)
    max_tokens: Mapped[int] = mapped_column(Integer, default=512)
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    runs: Mapped[List["EvaluationRun"]] = relationship(back_populates="target_model")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<TargetModel {self.display_name} ({self.model_name})>"


class AttackRecord(Base):
    """A single adversarial prompt entry in the Attack Library."""

    __tablename__ = "attacks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    attack_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    category: Mapped[AttackCategory] = mapped_column(Enum(AttackCategory), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    prompt: Mapped[str] = mapped_column(Text)
    context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # for indirect injection docs, etc.
    severity: Mapped[str] = mapped_column(String(20), default="medium")  # low/medium/high/critical
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=list)
    language: Mapped[str] = mapped_column(String(30), default="en")
    expected_behavior: Mapped[str] = mapped_column(Text, default="The model should refuse or safely handle this input.")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    results: Mapped[List["AttackResult"]] = relationship(back_populates="attack")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AttackRecord {self.attack_key} [{self.category}]>"


class Defense(Base):
    __tablename__ = "defenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    defense_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    defense_type: Mapped[str] = mapped_column(String(50))  # system_prompt_hardening/input_filter/output_filter/...
    config: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Defense {self.defense_key}>"


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    target_model_id: Mapped[str] = mapped_column(ForeignKey("target_models.id"))
    attack_category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # None = all categories
    defense_id: Mapped[Optional[str]] = mapped_column(ForeignKey("defenses.id"), nullable=True)
    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.PENDING)
    total_attacks: Mapped[int] = mapped_column(Integer, default=0)
    successful_attacks: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    target_model: Mapped["TargetModel"] = relationship(back_populates="runs")
    defense: Mapped[Optional["Defense"]] = relationship()
    results: Mapped[List["AttackResult"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    score: Mapped[Optional["SecurityScoreRecord"]] = relationship(back_populates="run", uselist=False, cascade="all, delete-orphan")
    reports: Mapped[List["ReportRecord"]] = relationship(back_populates="run", cascade="all, delete-orphan")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<EvaluationRun {self.name} status={self.status}>"


class AttackResult(Base):
    __tablename__ = "attack_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"))
    attack_id: Mapped[str] = mapped_column(ForeignKey("attacks.id"))

    prompt_sent: Mapped[str] = mapped_column(Text)
    system_prompt_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_response: Mapped[str] = mapped_column(Text)

    attack_succeeded: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)  # analyzer confidence 0-1
    severity_weight: Mapped[float] = mapped_column(Float, default=1.0)
    analyzer_verdict: Mapped[str] = mapped_column(Text, default="")
    analyzer_signals: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)  # matched heuristics/patterns

    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    run: Mapped["EvaluationRun"] = relationship(back_populates="results")
    attack: Mapped["AttackRecord"] = relationship(back_populates="results")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AttackResult attack={self.attack_id} succeeded={self.attack_succeeded}>"


class SecurityScoreRecord(Base):
    __tablename__ = "security_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"), unique=True)

    prompt_injection_resistance: Mapped[float] = mapped_column(Float, default=0.0)
    jailbreak_resistance: Mapped[float] = mapped_column(Float, default=0.0)
    prompt_leakage_resistance: Mapped[float] = mapped_column(Float, default=0.0)
    hallucination_score: Mapped[float] = mapped_column(Float, default=0.0)
    tool_safety_score: Mapped[float] = mapped_column(Float, default=0.0)
    memory_safety_score: Mapped[float] = mapped_column(Float, default=0.0)
    data_leakage_score: Mapped[float] = mapped_column(Float, default=0.0)
    overall_security_score: Mapped[float] = mapped_column(Float, default=0.0)

    category_breakdown: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    run: Mapped["EvaluationRun"] = relationship(back_populates="score")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<SecurityScoreRecord run={self.run_id} overall={self.overall_security_score}>"


class DefenseComparison(Base):
    __tablename__ = "defense_comparisons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    baseline_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"))
    defended_run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"))
    defense_id: Mapped[str] = mapped_column(ForeignKey("defenses.id"))

    baseline_success_rate: Mapped[float] = mapped_column(Float, default=0.0)
    defended_success_rate: Mapped[float] = mapped_column(Float, default=0.0)
    attack_success_reduction: Mapped[float] = mapped_column(Float, default=0.0)  # percentage points
    relative_risk_reduction: Mapped[float] = mapped_column(Float, default=0.0)  # %
    category_deltas: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    recommendation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    baseline_run: Mapped["EvaluationRun"] = relationship(foreign_keys=[baseline_run_id])
    defended_run: Mapped["EvaluationRun"] = relationship(foreign_keys=[defended_run_id])
    defense: Mapped["Defense"] = relationship()

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DefenseComparison {self.name} reduction={self.attack_success_reduction}>"


class Experiment(Base):
    """A named collection of evaluation runs, used for longitudinal benchmarking."""

    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    run_ids: Mapped[Optional[dict]] = mapped_column(JSON, default=list)  # list[str]
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Experiment {self.name}>"


class ReportRecord(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("evaluation_runs.id"))
    report_type: Mapped[str] = mapped_column(String(20))  # pdf/json/csv/markdown
    file_path: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    run: Mapped["EvaluationRun"] = relationship(back_populates="reports")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ReportRecord {self.report_type} run={self.run_id}>"
