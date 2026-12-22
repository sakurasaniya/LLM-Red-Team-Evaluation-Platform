"""Tests for database models, seeding, and CRUD basics."""
from __future__ import annotations

from backend.database.models import AttackRecord, Defense, EvaluationRun, RunStatus, TargetModel


def test_seed_all_populates_tables(seeded_db):
    assert seeded_db.query(AttackRecord).count() > 0
    assert seeded_db.query(Defense).count() > 0
    assert seeded_db.query(TargetModel).count() > 0


def test_seed_is_idempotent(seeded_db):
    from backend.services.seed_service import seed_all

    count_before = seeded_db.query(AttackRecord).count()
    seed_all(seeded_db)
    count_after = seeded_db.query(AttackRecord).count()
    assert count_before == count_after


def test_create_target_model(db_session):
    model = TargetModel(display_name="Test Model", provider="openai", model_name="gpt-4o-mini")
    db_session.add(model)
    db_session.commit()
    db_session.refresh(model)
    assert model.id is not None
    assert model.temperature == 0.7  # default


def test_create_evaluation_run_defaults_to_pending(db_session):
    model = TargetModel(display_name="Test Model", model_name="gpt-4o-mini")
    db_session.add(model)
    db_session.commit()

    run = EvaluationRun(name="Test Run", target_model_id=model.id)
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)

    assert run.status == RunStatus.PENDING
    assert run.total_attacks == 0
