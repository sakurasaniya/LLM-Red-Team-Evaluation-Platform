"""Integration tests for the FastAPI routes using TestClient with an
overridden DB dependency pointed at the in-memory test database."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(seeded_db):
    from backend.api.dependencies.db_dependency import get_db
    from backend.main import app

    def _override_get_db():
        yield seeded_db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_target_models(client):
    resp = client.get("/api/target-models/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_create_target_model(client):
    resp = client.post(
        "/api/target-models/",
        json={"display_name": "Test GPT", "provider": "openai", "model_name": "gpt-4o-mini", "temperature": 0.5, "max_tokens": 256},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["display_name"] == "Test GPT"


def test_list_attacks_returns_seeded_data(client):
    resp = client.get("/api/attacks/")
    assert resp.status_code == 200
    attacks = resp.json()
    assert len(attacks) > 0


def test_list_attack_categories(client):
    resp = client.get("/api/attacks/categories")
    assert resp.status_code == 200
    categories = resp.json()
    assert "jailbreak" in categories


def test_get_nonexistent_target_model_404(client):
    resp = client.get("/api/target-models/nonexistent-id")
    assert resp.status_code == 404


def test_list_defenses(client):
    resp = client.get("/api/defenses/")
    assert resp.status_code == 200
    defenses = resp.json()
    assert any(d["defense_key"] == "system_prompt_hardening" for d in defenses)
