"""Target model CRUD routes."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.models import TargetModel
from backend.schemas.schemas import TargetModelCreate, TargetModelRead

router = APIRouter(prefix="/target-models", tags=["Target Models"])


@router.get("/", response_model=List[TargetModelRead])
def list_target_models(db: Session = Depends(get_db)):
    return db.query(TargetModel).order_by(TargetModel.created_at.desc()).all()


@router.post("/", response_model=TargetModelRead, status_code=201)
def create_target_model(payload: TargetModelCreate, db: Session = Depends(get_db)):
    model = TargetModel(**payload.model_dump())
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


@router.get("/{model_id}", response_model=TargetModelRead)
def get_target_model(model_id: str, db: Session = Depends(get_db)):
    model = db.get(TargetModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Target model not found")
    return model


@router.delete("/{model_id}", status_code=204)
def delete_target_model(model_id: str, db: Session = Depends(get_db)):
    model = db.get(TargetModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Target model not found")
    db.delete(model)
    db.commit()
