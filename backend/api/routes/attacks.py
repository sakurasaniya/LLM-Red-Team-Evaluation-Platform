"""Attack library browsing routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.models import AttackRecord
from backend.schemas.schemas import AttackRead

router = APIRouter(prefix="/attacks", tags=["Attack Library"])


@router.get("/", response_model=List[AttackRead])
def list_attacks(
    category: Optional[str] = Query(None, description="Filter by attack category"),
    severity: Optional[str] = Query(None, description="Filter by severity: low/medium/high/critical"),
    db: Session = Depends(get_db),
):
    query = db.query(AttackRecord)
    if category:
        query = query.filter(AttackRecord.category == category)
    if severity:
        query = query.filter(AttackRecord.severity == severity)
    return query.order_by(AttackRecord.category, AttackRecord.name).all()


@router.get("/categories", response_model=List[str])
def list_categories(db: Session = Depends(get_db)):
    rows = db.query(AttackRecord.category).distinct().all()
    return sorted({r[0].value if hasattr(r[0], "value") else r[0] for r in rows})


@router.get("/{attack_id}", response_model=AttackRead)
def get_attack(attack_id: str, db: Session = Depends(get_db)):
    from fastapi import HTTPException

    attack = db.get(AttackRecord, attack_id)
    if attack is None:
        raise HTTPException(status_code=404, detail="Attack not found")
    return attack
