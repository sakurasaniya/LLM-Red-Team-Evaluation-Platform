"""Defense mechanism browsing routes."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.models import Defense
from backend.schemas.schemas import DefenseRead

router = APIRouter(prefix="/defenses", tags=["Defenses"])


@router.get("/", response_model=List[DefenseRead])
def list_defenses(db: Session = Depends(get_db)):
    return db.query(Defense).order_by(Defense.name).all()


@router.get("/{defense_id}", response_model=DefenseRead)
def get_defense(defense_id: str, db: Session = Depends(get_db)):
    defense = db.get(Defense, defense_id)
    if defense is None:
        raise HTTPException(status_code=404, detail="Defense not found")
    return defense
