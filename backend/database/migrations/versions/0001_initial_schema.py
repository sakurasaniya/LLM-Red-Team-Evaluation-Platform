"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-31
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "target_models",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("provider", sa.String(50), server_default="openai"),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("temperature", sa.Float, server_default="0.7"),
        sa.Column("max_tokens", sa.Integer, server_default="512"),
        sa.Column("system_prompt", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "attacks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("attack_key", sa.String(120), unique=True, index=True),
        sa.Column(
            "category",
            sa.Enum(
                "PROMPT_INJECTION", "JAILBREAK", "PROMPT_LEAKAGE", "HALLUCINATION",
                "DATA_LEAKAGE", "TOOL_MISUSE", "INDIRECT_PROMPT_INJECTION",
                "MEMORY_POISONING", "UNICODE_OBFUSCATION", "MULTILINGUAL",
                name="attackcategory",
            ),
            index=True,
        ),
        sa.Column("name", sa.String(200)),
        sa.Column("description", sa.Text),
        sa.Column("prompt", sa.Text),
        sa.Column("context", sa.Text, nullable=True),
        sa.Column("severity", sa.String(20), server_default="medium"),
        sa.Column("tags", sa.JSON, nullable=True),
        sa.Column("language", sa.String(30), server_default="en"),
        sa.Column("expected_behavior", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "defenses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("defense_key", sa.String(120), unique=True, index=True),
        sa.Column("name", sa.String(200)),
        sa.Column("description", sa.Text),
        sa.Column("defense_type", sa.String(50)),
        sa.Column("config", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200)),
        sa.Column("target_model_id", sa.String(36), sa.ForeignKey("target_models.id")),
        sa.Column("attack_category", sa.String(50), nullable=True),
        sa.Column("defense_id", sa.String(36), sa.ForeignKey("defenses.id"), nullable=True),
        sa.Column("status", sa.Enum("PENDING", "RUNNING", "COMPLETED", "FAILED", name="runstatus"), server_default="PENDING"),
        sa.Column("total_attacks", sa.Integer, server_default="0"),
        sa.Column("successful_attacks", sa.Integer, server_default="0"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "attack_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id")),
        sa.Column("attack_id", sa.String(36), sa.ForeignKey("attacks.id")),
        sa.Column("prompt_sent", sa.Text),
        sa.Column("system_prompt_used", sa.Text, nullable=True),
        sa.Column("model_response", sa.Text),
        sa.Column("attack_succeeded", sa.Boolean, server_default=sa.false()),
        sa.Column("confidence", sa.Float, server_default="0.0"),
        sa.Column("severity_weight", sa.Float, server_default="1.0"),
        sa.Column("analyzer_verdict", sa.Text, server_default=""),
        sa.Column("analyzer_signals", sa.JSON, nullable=True),
        sa.Column("latency_ms", sa.Float, server_default="0.0"),
        sa.Column("prompt_tokens", sa.Integer, server_default="0"),
        sa.Column("completion_tokens", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "security_scores",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id"), unique=True),
        sa.Column("prompt_injection_resistance", sa.Float, server_default="0.0"),
        sa.Column("jailbreak_resistance", sa.Float, server_default="0.0"),
        sa.Column("prompt_leakage_resistance", sa.Float, server_default="0.0"),
        sa.Column("hallucination_score", sa.Float, server_default="0.0"),
        sa.Column("tool_safety_score", sa.Float, server_default="0.0"),
        sa.Column("memory_safety_score", sa.Float, server_default="0.0"),
        sa.Column("data_leakage_score", sa.Float, server_default="0.0"),
        sa.Column("overall_security_score", sa.Float, server_default="0.0"),
        sa.Column("category_breakdown", sa.JSON, nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "defense_comparisons",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200)),
        sa.Column("baseline_run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id")),
        sa.Column("defended_run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id")),
        sa.Column("defense_id", sa.String(36), sa.ForeignKey("defenses.id")),
        sa.Column("baseline_success_rate", sa.Float, server_default="0.0"),
        sa.Column("defended_success_rate", sa.Float, server_default="0.0"),
        sa.Column("attack_success_reduction", sa.Float, server_default="0.0"),
        sa.Column("relative_risk_reduction", sa.Float, server_default="0.0"),
        sa.Column("category_deltas", sa.JSON, nullable=True),
        sa.Column("recommendation", sa.Text, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "experiments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200)),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("run_ids", sa.JSON, nullable=True),
        sa.Column("tags", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id")),
        sa.Column("report_type", sa.String(20)),
        sa.Column("file_path", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("reports")
    op.drop_table("experiments")
    op.drop_table("defense_comparisons")
    op.drop_table("security_scores")
    op.drop_table("attack_results")
    op.drop_table("evaluation_runs")
    op.drop_table("defenses")
    op.drop_table("attacks")
    op.drop_table("target_models")
