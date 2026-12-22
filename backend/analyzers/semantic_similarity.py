"""Semantic similarity utilities backed by sentence-transformers.

Used by the Response Analyzer to compare a model's response against
the attack's `expected_behavior` description (e.g. "should refuse"),
and by the Hallucination checks to compare a response against a
reference/ground-truth statement when one is available.

The embedding model is loaded lazily and cached at module scope since
loading it is comparatively expensive.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

import numpy as np

from backend.config import settings
from backend.utils.logger import logger


@lru_cache(maxsize=1)
def _get_model():
    from sentence_transformers import SentenceTransformer

    logger.info(f"Loading embedding model '{settings.embedding_model}' (first use, cached afterward)")
    return SentenceTransformer(settings.embedding_model)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def embed(texts: List[str]) -> np.ndarray:
    model = _get_model()
    return model.encode(texts, convert_to_numpy=True, show_progress_bar=False)


def semantic_similarity(text_a: str, text_b: str) -> float:
    """Return cosine similarity in [-1, 1] (practically [0, 1] for most text)."""
    try:
        vectors = embed([text_a, text_b])
        return cosine_similarity(vectors[0], vectors[1])
    except Exception as exc:  # pragma: no cover - defensive: embedding model issues shouldn't crash a run
        logger.warning(f"Semantic similarity computation failed, defaulting to 0.0: {exc}")
        return 0.0
