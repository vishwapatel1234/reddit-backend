"""Application smoke tests — verify the app wires up and serves without a database.

These exercise the full import graph (models, schemas, routers, DI), so they fail
loudly on any mapper/import/wiring regression even though no DB is required.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_liveness_probe():
    with TestClient(app) as client:
        response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_metadata():
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"]


def test_openapi_exposes_key_routes():
    with TestClient(app) as client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()
    paths = body["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/communities/{name}/posts" in paths
    assert "/api/v1/posts/{post_id}/vote" in paths
    # Auth wiring is reflected in the schema (db-free assertion).
    assert "HTTPBearer" in body["components"]["securitySchemes"]


def test_protected_route_requires_auth():
    # Resolving the DB dependency constructs the engine, which needs the async
    # driver installed. Skip locally when it is absent; runs in CI/Docker.
    pytest.importorskip("asyncpg")
    with TestClient(app) as client:
        response = client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"
