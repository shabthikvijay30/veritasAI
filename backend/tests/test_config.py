"""Tests for Pydantic Settings .env loading, startup validation, and key diagnostics."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import (
    Settings,
    check_configuration,
    mask_api_key,
    resolve_env_files,
    validate_startup_configuration,
)
from app.core.exceptions import GeminiServiceException, TavilyServiceException
from app.main import app
from app.services.gemini_client import GeminiClient
from app.services.search_service import SearchService
from app.services.tavily_client import TavilyClient


def test_valid_env_loads_from_backend_dir_and_masks_secrets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    backend_dir = tmp_path / "backend"
    backend_dir.mkdir()
    env_file = backend_dir / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=AIzaSyValidTestKey1234567890\n"
        "TAVILY_API_KEY=tvly-prodValidTestKey1234567890\n",
        encoding="utf-8",
    )

    monkeypatch.chdir(backend_dir)
    resolved = resolve_env_files(backend_dir)
    loaded = Settings(_env_file=env_file)
    status = check_configuration(loaded, env_files=(env_file,), cwd=backend_dir)

    assert env_file.resolve() in resolved
    assert status.env_found is True
    assert status.resolved_env_path == str(env_file.resolve())
    assert status.settings_loaded is True
    assert status.gemini_configured is True
    assert status.tavily_configured is True
    assert status.is_valid is True
    assert status.errors == []
    assert status.tavily_masked == "tvly-************"
    assert status.gemini_masked == "AIza************"
    assert "AIzaSyValidTestKey1234567890" not in status.model_dump_json()
    assert "tvly-prodValidTestKey1234567890" not in status.model_dump_json()

    # Verify dependency injection passes Settings into SearchService -> TavilyClient.
    tavily_client = TavilyClient(settings=loaded)
    search_service = SearchService(tavily_client=tavily_client, settings=loaded)
    assert search_service._client is tavily_client
    assert tavily_client._api_key == "tvly-prodValidTestKey1234567890"


@pytest.mark.asyncio
async def test_missing_env_file_reports_structured_diagnostics(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    missing_env = tmp_path / "nonexistent.env"
    loaded = Settings(_env_file=missing_env)
    status = check_configuration(loaded, env_files=(missing_env,), cwd=tmp_path)

    assert status.env_found is False
    assert status.resolved_env_path is None
    assert status.gemini_configured is False
    assert status.tavily_configured is False
    assert ".env file not found" in status.errors
    assert "TAVILY_API_KEY missing" in status.errors
    assert "GEMINI_API_KEY missing" in status.errors

    tavily_client = TavilyClient(settings=loaded)
    with pytest.raises(TavilyServiceException) as exc_info:
        await tavily_client.search("test claim")
    assert exc_info.value.code == "TAVILY_NOT_CONFIGURED"
    assert "Configuration Error" in exc_info.value.message
    assert "TAVILY_API_KEY missing" in exc_info.value.message


@pytest.mark.asyncio
async def test_missing_tavily_key_when_env_exists(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=AIzaSyValidTestKey1234567890\n", encoding="utf-8")

    loaded = Settings(_env_file=env_file)
    status = check_configuration(loaded, env_files=(env_file,), cwd=tmp_path)

    assert status.env_found is True
    assert status.gemini_configured is True
    assert status.tavily_configured is False
    assert "TAVILY_API_KEY missing" in status.errors
    assert "GEMINI_API_KEY missing" not in status.errors

    tavily_client = TavilyClient(settings=loaded)
    with pytest.raises(TavilyServiceException) as exc_info:
        await tavily_client.search("test claim")
    assert "TAVILY_API_KEY missing" in exc_info.value.message


@pytest.mark.asyncio
async def test_missing_gemini_key_and_empty_or_bad_format_keys(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=\n"
        "TAVILY_API_KEY=bad_prefix_key_12345\n",
        encoding="utf-8",
    )

    loaded = Settings(_env_file=env_file)
    status = check_configuration(loaded, env_files=(env_file,), cwd=tmp_path)

    assert status.env_found is True
    assert status.gemini_configured is False
    assert status.tavily_configured is False
    assert "GEMINI_API_KEY: Empty API key" in status.errors
    assert any("Invalid API key format" in err for err in status.errors)

    gemini_client = GeminiClient(settings=loaded)
    with pytest.raises(GeminiServiceException) as exc_info:
        await gemini_client.generate_text("hello")
    assert exc_info.value.code == "GEMINI_NOT_CONFIGURED"
    assert "Empty API key" in exc_info.value.message


def test_invalid_key_names_detected_in_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_KEY=AIzaSyValidTestKey1234567890\n"
        "TAVILY_KEY=tvly-validKey1234567890\n",
        encoding="utf-8",
    )

    loaded = Settings(_env_file=env_file)
    status = check_configuration(loaded, env_files=(env_file,), cwd=tmp_path)

    assert status.gemini_configured is False
    assert status.tavily_configured is False
    assert any("GEMINI_KEY (did you mean GEMINI_API_KEY?)" in item for item in status.invalid_key_names)
    assert any("TAVILY_KEY (did you mean TAVILY_API_KEY?)" in item for item in status.invalid_key_names)
    assert status.warnings


def test_startup_validation_logs_masked_status_and_app_lifespan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    env_file = tmp_path / ".env"
    secret_gemini = "AIzaSySecretStartupKey99999"
    secret_tavily = "tvly-SecretStartupKey99999"
    env_file.write_text(
        f"GEMINI_API_KEY={secret_gemini}\nTAVILY_API_KEY={secret_tavily}\n",
        encoding="utf-8",
    )

    loaded = Settings(_env_file=env_file)
    with caplog.at_level("INFO"):
        status = validate_startup_configuration(
            loaded,
            env_files=(env_file,),
            cwd=tmp_path,
        )

    assert status.is_valid is True
    combined_logs = "\n".join(caplog.messages)
    assert "✓ .env loaded" in combined_logs
    assert "✓ Gemini key detected" in combined_logs
    assert "✓ Tavily key detected" in combined_logs
    assert "tvly-************" in combined_logs
    assert secret_gemini not in combined_logs
    assert secret_tavily not in combined_logs

    # Missing keys path logs explicit failure indicators.
    caplog.clear()
    empty_settings = Settings(_env_file=tmp_path / "missing.env")
    with caplog.at_level("ERROR"):
        missing_status = validate_startup_configuration(
            empty_settings,
            env_files=(tmp_path / "missing.env",),
            cwd=tmp_path,
        )
    assert missing_status.is_valid is False
    error_logs = "\n".join(caplog.messages)
    assert "✗ .env file not found" in error_logs
    assert "✗ Gemini key missing" in error_logs
    assert "✗ Tavily key missing" in error_logs

    # Verify FastAPI lifespan runs startup validation without crashing.
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert mask_api_key("tvly-abc123456") == "tvly-************"
