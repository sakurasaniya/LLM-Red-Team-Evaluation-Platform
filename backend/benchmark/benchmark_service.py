"""Benchmark facade.

The actual benchmark/experiment-tracking logic lives in
`backend.services.experiment_service.ExperimentService` (co-located with
the other services for consistency with the service/repository pattern).
This module re-exports it under `backend.benchmark` so the package
layout matches the platform's documented architecture, and so CLI/
notebook users can `from backend.benchmark import ExperimentService`.
"""
from backend.services.experiment_service import ExperimentService

__all__ = ["ExperimentService"]
