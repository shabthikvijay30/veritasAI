"""Phase 1 smoke tests for health endpoint, middleware, and error envelope."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_expected_contract() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers

    data = response.json()
    assert data["status"] in {"healthy", "degraded"}
    assert "application" in data
    assert "version" in data
    assert data["database"] == "connected"
    assert isinstance(data["gemini_configured"], bool)
    assert isinstance(data["tavily_configured"], bool)
    assert "timestamp" in data
    assert "gemini_api_key" not in data
    assert "tavily_api_key" not in data


def test_not_found_uses_consistent_error_envelope() -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404

    payload = response.json()
    assert "error" in payload
    error = payload["error"]
    assert error["code"] == "HTTP_404"
    assert error["path"] == "/api/does-not-exist"
    assert "message" in error
    assert "timestamp" in error
