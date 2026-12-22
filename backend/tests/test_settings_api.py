"""Tests for /api/settings/system-status and /api/settings/diagnostics endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app


def test_system_status_and_diagnostics_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret_gemini = "AIzaSySettingsSecretTestKey12345"
    secret_tavily = "tvly-SettingsSecretTestKey12345"
    fake_settings = Settings(
        GEMINI_API_KEY=secret_gemini,
        TAVILY_API_KEY=secret_tavily,
        DEBUG=True,
    )
    monkeypatch.setattr("app.api.routes.settings.get_settings", lambda: fake_settings)
    monkeypatch.setattr("app.api.routes.settings.check_database_connection", lambda: True)

    client = TestClient(app)

    status_res = client.get("/api/settings/system-status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["gemini"] is True
    assert status_data["tavily"] is True
    assert status_data["database"] is True
    assert status_data["langgraph"] is True
    assert status_data["websocket"] is True
    assert status_data["environment"] == "Development"
    assert "version" in status_data
    assert "server_time" in status_data
    assert secret_gemini not in status_res.text
    assert secret_tavily not in status_res.text

    diag_res = client.get("/api/settings/diagnostics")
    assert diag_res.status_code == 200
    diag_data = diag_res.json()
    assert diag_data["healthy"] is True
    assert len(diag_data["checks"]) == 5
    texts = [c["status_text"] for c in diag_data["checks"]]
    assert "✓ Gemini configured" in texts
    assert "✓ Tavily configured" in texts
    assert "✓ Database connected" in texts
    assert "✓ LangGraph initialized" in texts
    assert "✓ WebSocket available" in texts
    assert secret_gemini not in diag_res.text
    assert secret_tavily not in diag_res.text


def test_system_status_and_diagnostics_when_keys_or_db_missing(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing_env = tmp_path / "missing.env"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    empty_settings = Settings(_env_file=missing_env, GEMINI_API_KEY="", TAVILY_API_KEY="")

    monkeypatch.setattr("app.api.routes.settings.get_settings", lambda: empty_settings)
    monkeypatch.setattr("app.api.routes.settings.check_database_connection", lambda: False)

    client = TestClient(app)

    status_res = client.get("/api/settings/system-status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["gemini"] is False
    assert status_data["tavily"] is False
    assert status_data["database"] is False

    diag_res = client.get("/api/settings/diagnostics")
    assert diag_res.status_code == 200
    diag_data = diag_res.json()
    assert diag_data["healthy"] is False
    by_key = {c["key"]: c for c in diag_data["checks"]}
    assert by_key["gemini"]["passed"] is False
    assert by_key["tavily"]["passed"] is False
    assert by_key["database"]["passed"] is False
    assert "TAVILY_API_KEY" in by_key["tavily"]["explanation"] or ".env" in by_key["tavily"]["explanation"]
