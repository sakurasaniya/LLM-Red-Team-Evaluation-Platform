"""Experiment / benchmark tracking routes."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.models import Experiment
from backend.schemas.schemas import ExperimentCreate, ExperimentRead
from backend.services.experiment_service import ExperimentService

router = APIRouter(prefix="/experiments", tags=["Experiments / Benchmarking"])


@router.post("/", response_model=ExperimentRead, status_code=201)
def create_experiment(payload: ExperimentCreate, db: Session = Depends(get_db)):
    service = ExperimentService(db)
    return service.create_experiment(payload.name, payload.description, payload.run_ids, payload.tags)


@router.get("/", response_model=List[ExperimentRead])
def list_experiments(db: Session = Depends(get_db)):
    return db.query(Experiment).order_by(Experiment.created_at.desc()).all()


@router.get("/{experiment_id}", response_model=ExperimentRead)
def get_experiment(experiment_id: str, db: Session = Depends(get_db)):
    experiment = db.get(Experiment, experiment_id)
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment


@router.post("/{experiment_id}/runs/{run_id}", response_model=ExperimentRead)
def add_run_to_experiment(experiment_id: str, run_id: str, db: Session = Depends(get_db)):
    service = ExperimentService(db)
    return service.add_run(experiment_id, run_id)


@router.get("/{experiment_id}/benchmark-table", response_model=List[Dict[str, Any]])
def get_benchmark_table(experiment_id: str, db: Session = Depends(get_db)):
    service = ExperimentService(db)
    return service.get_benchmark_table(experiment_id)
