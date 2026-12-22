"""Report generation and download routes."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.api.dependencies.db_dependency import get_db
from backend.database.models import ReportRecord
from backend.schemas.schemas import ReportGenerateRequest, ReportRead
from backend.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])

_MEDIA_TYPES = {
    "pdf": "application/pdf",
    "json": "application/json",
    "csv": "text/csv",
    "markdown": "text/markdown",
}


@router.post("/", response_model=ReportRead, status_code=201)
def generate_report(payload: ReportGenerateRequest, db: Session = Depends(get_db)):
    service = ReportService(db)
    return service.generate_report(payload.run_id, payload.report_type)


@router.get("/", response_model=List[ReportRead])
def list_reports(run_id: str | None = None, db: Session = Depends(get_db)):
    query = db.query(ReportRecord)
    if run_id:
        query = query.filter(ReportRecord.run_id == run_id)
    return query.order_by(ReportRecord.created_at.desc()).all()


@router.get("/{report_id}/download")
def download_report(report_id: str, db: Session = Depends(get_db)):
    report = db.get(ReportRecord, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(
        path=report.file_path,
        media_type=_MEDIA_TYPES.get(report.report_type, "application/octet-stream"),
        filename=report.file_path.split("/")[-1],
    )
