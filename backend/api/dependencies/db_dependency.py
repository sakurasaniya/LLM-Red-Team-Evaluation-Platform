"""Re-exports the DB session dependency for use in route modules, kept
in its own module under api/dependencies per the project's layered
architecture (routes should not import directly from database.db)."""
from backend.database.db import get_db

__all__ = ["get_db"]
