"""Thin HTTP client wrapping the FastAPI backend for the Streamlit frontend.

Centralized here so every page uses consistent error handling and base
URL configuration (from `BACKEND_API_URL` env var).
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import requests
import streamlit as st

BACKEND_API_URL = os.environ.get("BACKEND_API_URL", "http://localhost:8000")
API_BASE = f"{BACKEND_API_URL}/api"


class APIClientError(Exception):
    pass


def _handle_response(resp: requests.Response) -> Any:
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise APIClientError(f"[{resp.status_code}] {detail}")
    if resp.status_code == 204 or not resp.content:
        return None
    return resp.json()


def get(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    resp = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
    return _handle_response(resp)


def post(path: str, json: Optional[Dict[str, Any]] = None, params: Optional[Dict[str, Any]] = None) -> Any:
    resp = requests.post(f"{API_BASE}{path}", json=json, params=params, timeout=60)
    return _handle_response(resp)


def delete(path: str) -> Any:
    resp = requests.delete(f"{API_BASE}{path}", timeout=30)
    return _handle_response(resp)


def backend_is_reachable() -> bool:
    try:
        requests.get(f"{BACKEND_API_URL}/health", timeout=3)
        return True
    except requests.RequestException:
        return False


@st.cache_data(ttl=15)
def cached_get(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    """Short-TTL cached GET for reference/list data that doesn't change every second."""
    return get(path, params)


def list_target_models() -> List[Dict[str, Any]]:
    return get("/target-models/") or []


def list_defenses() -> List[Dict[str, Any]]:
    return get("/defenses/") or []


def list_attack_categories() -> List[str]:
    return get("/attacks/categories") or []


def list_attacks(category: Optional[str] = None) -> List[Dict[str, Any]]:
    params = {"category": category} if category else None
    return get("/attacks/", params=params) or []


def list_runs(status: Optional[str] = None) -> List[Dict[str, Any]]:
    params = {"status": status} if status else None
    return get("/evaluations/", params=params) or []


def get_run_detail(run_id: str) -> Dict[str, Any]:
    return get(f"/evaluations/{run_id}")
