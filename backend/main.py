"""FastAPI application entry point for the LLM Red Team Evaluation Platform."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.middleware.setup import register_exception_handlers, register_middleware
from backend.api.routes import (
    attacks,
    defense_comparisons,
    defenses,
    evaluations,
    experiments,
    reports,
    target_models,
)
import backend.attacks.loader  # noqa: F401 - populate attack registry at import time
from backend.config import settings
from backend.database.db import init_db, session_scope
from backend.services.seed_service import seed_all
from backend.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting LLM Red Team Evaluation Platform API...")
    init_db()
    with session_scope() as db:
        seed_all(db)
    logger.info("Startup complete: database initialized and seeded.")
    yield
    logger.info("Shutting down LLM Red Team Evaluation Platform API.")


app = FastAPI(
    title="LLM Red Team Evaluation Platform",
    description=(
        "Internal AI security evaluation platform for automated adversarial "
        "testing, security scoring, and defense benchmarking of LLMs."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

register_middleware(app)
register_exception_handlers(app)

app.include_router(target_models.router, prefix="/api")
app.include_router(attacks.router, prefix="/api")
app.include_router(defenses.router, prefix="/api")
app.include_router(evaluations.router, prefix="/api")
app.include_router(defense_comparisons.router, prefix="/api")
app.include_router(experiments.router, prefix="/api")
app.include_router(reports.router, prefix="/api")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "llm-redteam-evaluation-platform"}


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "LLM Red Team Evaluation Platform",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host=settings.api_host, port=settings.api_port, reload=settings.api_reload)
