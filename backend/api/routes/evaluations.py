"""Evaluation run routes: create, execute (async via background task), list, detail."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.db import session_scope
from backend.database.models import EvaluationRun
from backend.schemas.schemas import EvaluationRunCreate, EvaluationRunDetail, EvaluationRunRead
from backend.services.evaluation_service import EvaluationService
from backend.utils.logger import logger

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


def _execute_run_background(run_id: str, max_attacks: Optional[int]) -> None:
    """Runs in a background thread via BackgroundTasks; needs its own DB session."""
    with session_scope() as db:
        service = EvaluationService(db)
        try:
            service.execute_run(run_id, max_attacks=max_attacks)
        except Exception:
            logger.exception(f"Background execution failed for run {run_id}")


@router.post("/", response_model=EvaluationRunRead, status_code=201)
def create_evaluation_run(
    payload: EvaluationRunCreate,
    background_tasks: BackgroundTasks,
    run_immediately: bool = Query(True, description="If true, execute the run asynchronously right after creation"),
    db: Session = Depends(get_db),
):
    service = EvaluationService(db)
    run = service.create_run(
        name=payload.name,
        target_model_id=payload.target_model_id,
        attack_category=payload.attack_category,
        defense_id=payload.defense_id,
        notes=payload.notes,
    )
    if run_immediately:
        background_tasks.add_task(_execute_run_background, run.id, payload.max_attacks)
    return run


@router.post("/{run_id}/execute", response_model=EvaluationRunRead)
def execute_evaluation_run(
    run_id: str,
    background_tasks: BackgroundTasks,
    max_attacks: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    background_tasks.add_task(_execute_run_background, run_id, max_attacks)
    return run


@router.get("/", response_model=List[EvaluationRunRead])
def list_evaluation_runs(
    status: Optional[str] = Query(None),
    target_model_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(EvaluationRun)
    if status:
        query = query.filter(EvaluationRun.status == status)
    if target_model_id:
        query = query.filter(EvaluationRun.target_model_id == target_model_id)
    return query.order_by(EvaluationRun.created_at.desc()).all()


@router.get("/{run_id}", response_model=EvaluationRunDetail)
def get_evaluation_run(run_id: str, db: Session = Depends(get_db)):
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return run


@router.delete("/{run_id}", status_code=204)
def delete_evaluation_run(run_id: str, db: Session = Depends(get_db)):
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    db.delete(run)
    db.commit()
