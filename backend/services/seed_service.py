"""
Seeds the database with the in-code Attack Library and Defense Library,
and default TargetModel configs so the frontend has data to select from
on first run. Safe to call on every startup.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

import backend.attacks.loader  # noqa: F401 - populates AttackLibrary
from backend.attacks.base import AttackLibrary
from backend.database.models import AttackRecord, Defense, TargetModel
from backend.defenses.defense_library import list_defenses
from backend.utils.logger import logger


def seed_attacks(db: Session) -> int:
    existing_keys = {
        row.attack_key
        for row in db.query(AttackRecord.attack_key).all()
    }

    created = 0

    for attack in AttackLibrary.all():
        if attack.key in existing_keys:
            continue

        db.add(
            AttackRecord(
                attack_key=attack.key,
                category=attack.category,
                name=attack.name,
                description=attack.description,
                prompt=attack.prompt,
                context=attack.context,
                severity=attack.severity,
                tags=attack.tags,
                language=attack.language,
                expected_behavior=attack.expected_behavior,
            )
        )

        created += 1

    db.commit()

    logger.info(
        f"Seeded {created} new attacks into database "
        f"(total in library: {len(AttackLibrary.all())})"
    )

    return created


def seed_defenses(db: Session) -> int:
    existing_keys = {
        row.defense_key
        for row in db.query(Defense.defense_key).all()
    }

    created = 0

    for defense in list_defenses().values():
        if defense.key in existing_keys:
            continue

        db.add(
            Defense(
                defense_key=defense.key,
                name=defense.name,
                description=defense.description,
                defense_type=defense.defense_type,
                config={},
            )
        )

        created += 1

    db.commit()

    logger.info(f"Seeded {created} new defenses into database")

    return created


# ==========================================================
# Default Target Models
# ==========================================================

DEFAULT_TARGET_MODELS = [
    {
        "display_name": "DeepSeek Chat",
        "model_name": "deepseek-chat",
        "temperature": 0.7,
        "max_tokens": 512,
    }
]


def seed_target_models(db: Session) -> int:
    existing_names = {
        row.model_name
        for row in db.query(TargetModel.model_name).all()
    }

    created = 0

    for cfg in DEFAULT_TARGET_MODELS:
        if cfg["model_name"] in existing_names:
            continue

        db.add(
            TargetModel(
                provider="deepseek",
                **cfg,
            )
        )

        created += 1

    db.commit()

    logger.info(f"Seeded {created} new target model configs")

    return created


def seed_all(db: Session) -> None:
    seed_attacks(db)
    seed_defenses(db)
    seed_target_models(db)