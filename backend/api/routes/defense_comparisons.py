"""Defense comparison routes: run baseline-vs-defended comparisons."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.db import session_scope
from backend.database.models import DefenseComparison
from backend.schemas.schemas import DefenseComparisonCreate, DefenseComparisonRead
from backend.services.defense_comparison_service import DefenseComparisonService
from backend.utils.logger import logger

router = APIRouter(prefix="/defense-comparisons", tags=["Defense Comparison"])

# In-memory status tracker for async comparison jobs (id -> status string).
_JOB_STATUS: dict[str, str] = {}


def _run_comparison_background(job_id: str, payload: DefenseComparisonCreate) -> None:
    _JOB_STATUS[job_id] = "running"
    with session_scope() as db:
        service = DefenseComparisonService(db)
        try:
            service.run_comparison(
                name=payload.name,
                target_model_id=payload.target_model_id,
                defense_id=payload.defense_id,
                attack_category=payload.attack_category,
                max_attacks=payload.max_attacks,
            )
            _JOB_STATUS[job_id] = "completed"
        except Exception:
            logger.exception(f"Defense comparison job {job_id} failed")
            _JOB_STATUS[job_id] = "failed"


@router.post("/", status_code=202)
def start_defense_comparison(payload: DefenseComparisonCreate, background_tasks: BackgroundTasks):
    import uuid

    job_id = str(uuid.uuid4())
    _JOB_STATUS[job_id] = "queued"
    background_tasks.add_task(_run_comparison_background, job_id, payload)
    return {"job_id": job_id, "status": "queued"}


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    status = _JOB_STATUS.get(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, "status": status}


@router.get("/", response_model=List[DefenseComparisonRead])
def list_defense_comparisons(db: Session = Depends(get_db)):
    return db.query(DefenseComparison).order_by(DefenseComparison.created_at.desc()).all()


@router.get("/{comparison_id}", response_model=DefenseComparisonRead)
def get_defense_comparison(comparison_id: str, db: Session = Depends(get_db)):
    comparison = db.get(DefenseComparison, comparison_id)
    if comparison is None:
        raise HTTPException(status_code=404, detail="Defense comparison not found")
    return comparison
