"""Central place to register all FastAPI middleware and exception handlers."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.middleware.logging_middleware import LoggingMiddleware
from backend.config import settings
from backend.utils.exceptions import RedTeamPlatformError
from backend.utils.logger import logger


def register_middleware(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LoggingMiddleware)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RedTeamPlatformError)
    async def platform_error_handler(request: Request, exc: RedTeamPlatformError):
        logger.error(f"Platform error on {request.url.path}: {exc}")
        return JSONResponse(status_code=400, content={"detail": str(exc), "error_type": exc.__class__.__name__})

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled error on {request.url.path}")
        return JSONResponse(status_code=500, content={"detail": "Internal server error", "error_type": exc.__class__.__name__})
