"""Report Service.

Unified facade for generating PDF/JSON/CSV/Markdown reports for a given
evaluation run, and persisting a `ReportRecord` pointing at the
generated file.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.models import ReportRecord
from backend.reports.json_csv_generator import generate_csv_report, generate_json_report
from backend.reports.markdown_generator import generate_markdown_report
from backend.reports.pdf_generator import generate_pdf_report
from backend.reports.report_data import build_report_payload
from backend.utils.exceptions import ReportGenerationError
from backend.utils.logger import logger

_GENERATORS = {
    "pdf": (generate_pdf_report, "pdf"),
    "json": (generate_json_report, "json"),
    "csv": (generate_csv_report, "csv"),
    "markdown": (generate_markdown_report, "md"),
}


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def generate_report(self, run_id: str, report_type: str) -> ReportRecord:
        if report_type not in _GENERATORS:
            raise ReportGenerationError(f"Unsupported report type: {report_type}")

        payload = build_report_payload(self.db, run_id)
        generator_fn, extension = _GENERATORS[report_type]

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"{run_id}_{report_type}_{timestamp}.{extension}"
        output_path = Path(settings.reports_dir) / report_type / filename

        try:
            generator_fn(payload, output_path)
        except Exception as exc:
            logger.exception(f"Failed to generate {report_type} report for run {run_id}")
            raise ReportGenerationError(f"Failed to generate {report_type} report: {exc}") from exc

        record = ReportRecord(run_id=run_id, report_type=report_type, file_path=str(output_path))
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
