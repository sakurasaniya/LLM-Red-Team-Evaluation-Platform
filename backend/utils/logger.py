"""
Centralized Loguru logger configuration.

Import `logger` from this module anywhere in the codebase to get a
pre-configured logger that writes to both stdout and a rotating file.
"""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from backend.config import settings

_LOG_DIR = Path(settings.log_dir)
_LOG_DIR.mkdir(parents=True, exist_ok=True)

logger.remove()  # remove default handler

logger.add(
    sys.stdout,
    level=settings.log_level,
    colorize=True,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}:{function}:{line}</cyan> - <level>{message}</level>"
    ),
)

logger.add(
    _LOG_DIR / "app.log",
    level=settings.log_level,
    rotation="10 MB",
    retention="14 days",
    compression="zip",
    backtrace=True,
    diagnose=False,
    enqueue=True,
)

logger.add(
    _LOG_DIR / "errors.log",
    level="ERROR",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    backtrace=True,
    diagnose=False,
    enqueue=True,
)

__all__ = ["logger"]
