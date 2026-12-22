"""Database engine/session management.

Uses SQLAlchemy 2.0 style with a session-per-request pattern for
FastAPI (via `get_db` dependency) and a context-manager helper
(`session_scope`) for use in background/non-request code such as the
LangGraph pipeline or CLI scripts.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.config import settings

_IS_SQLITE = settings.database_url.startswith("sqlite")
_IS_SQLITE_MEMORY = settings.database_url in ("sqlite:///:memory:", "sqlite://")

# Ensure the sqlite data directory exists before the engine tries to open the file.
if _IS_SQLITE and not _IS_SQLITE_MEMORY:
    db_path = settings.database_url.split("///")[-1]
    Path(db_path).resolve().parent.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if _IS_SQLITE else {}
# In-memory sqlite needs a single shared connection (StaticPool), otherwise every
# checkout from the pool gets a fresh, empty database.
engine_kwargs = {"poolclass": StaticPool} if _IS_SQLITE_MEMORY else {"pool_pre_ping": True}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    future=True,
    **engine_kwargs,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a request-scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Context manager for scripts/background jobs that need a DB session."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. In production, prefer Alembic migrations."""
    from backend.database import models  # noqa: F401 (register models on Base)

    Base.metadata.create_all(bind=engine)
