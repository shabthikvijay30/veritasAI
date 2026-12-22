"""Environment-driven application configuration, diagnostics, and startup validation."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, PrivateAttr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.logging import get_logger

logger = get_logger(__name__)

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent

REQUIRED_API_KEY_NAMES: tuple[str, str] = ("GEMINI_API_KEY", "TAVILY_API_KEY")

_KEY_TYPO_ALIASES: dict[str, str] = {
    "GEMINI_KEY": "GEMINI_API_KEY",
    "GEMINI_API": "GEMINI_API_KEY",
    "GOOGLE_GEMINI_API_KEY": "GEMINI_API_KEY",
    "TAVILY_KEY": "TAVILY_API_KEY",
    "TAVILY_API": "TAVILY_API_KEY",
    "TAVILY_TOKEN": "TAVILY_API_KEY",
}

_PLACEHOLDER_MARKERS: tuple[str, ...] = (
    "your_",
    "changeme",
    "replace_me",
    "placeholder",
    "<",
    ">",
)


def resolve_env_files(cwd: Path | None = None) -> tuple[Path, ...]:
    """Return ordered candidate ``.env`` paths covering root, backend, and CWD."""
    working_dir = (cwd or Path.cwd()).resolve()
    candidates = [
        _ROOT_DIR / ".env",
        _BACKEND_DIR / ".env",
        working_dir / ".env",
    ]
    deduped: list[Path] = []
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            deduped.append(resolved)
    return tuple(deduped)


def find_existing_env_files(env_files: tuple[Path, ...] | None = None) -> list[Path]:
    """Return all candidate ``.env`` paths that actually exist on disk."""
    candidates = env_files if env_files is not None else resolve_env_files()
    return [path for path in candidates if path.is_file()]


def mask_api_key(value: str | None) -> str | None:
    """Return a masked representation of an API key (e.g. ``tvly-************``)."""
    if not value or not value.strip():
        return None
    stripped = value.strip()
    if stripped.startswith("tvly-"):
        return "tvly-************"
    if len(stripped) <= 4:
        return "*" * len(stripped)
    return f"{stripped[:4]}{'*' * 12}"


def validate_api_key_format(
    var_name: str,
    value: str | None,
    *,
    enforce_tavily_prefix: bool = True,
) -> str | None:
    """Validate an API key value and return a diagnostic error string if invalid."""
    if value is None or value == "":
        return f"{var_name} missing"
    stripped = value.strip()
    if not stripped:
        return f"{var_name}: Empty API key"
    if any(ch.isspace() for ch in stripped):
        return f"{var_name}: Invalid API key format (contains whitespace)"
    lowered = stripped.lower()
    if any(marker in lowered for marker in _PLACEHOLDER_MARKERS) or len(stripped) < 8:
        return f"{var_name}: Invalid API key format"
    if (
        enforce_tavily_prefix
        and var_name == "TAVILY_API_KEY"
        and not stripped.startswith("tvly-")
    ):
        return f"{var_name}: Invalid API key format (expected 'tvly-' prefix)"
    return None


def inspect_env_file_keys(env_files: list[Path]) -> tuple[set[str], list[str]]:
    """Read only key names (never values) from existing ``.env`` files to detect typos."""
    declared_keys: set[str] = set()
    invalid_names: list[str] = []

    for env_path in env_files:
        try:
            content = env_path.read_text(encoding="utf-8")
        except OSError:
            continue
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key_name = line.split("=", 1)[0].strip()
            if key_name.startswith("export "):
                key_name = key_name[len("export ") :].strip()
            if not key_name:
                continue
            declared_keys.add(key_name)
            upper_key = key_name.upper()
            if upper_key in _KEY_TYPO_ALIASES:
                invalid_names.append(
                    f"{key_name} (did you mean {_KEY_TYPO_ALIASES[upper_key]}?)"
                )

    return declared_keys, list(dict.fromkeys(invalid_names))


class ConfigurationStatus(BaseModel):
    """Secret-free configuration self-check report."""

    env_found: bool
    resolved_env_path: str | None = None
    searched_env_paths: list[str] = Field(default_factory=list)
    cwd: str
    settings_loaded: bool = True
    gemini_configured: bool
    tavily_configured: bool
    gemini_masked: str | None = None
    tavily_masked: str | None = None
    invalid_key_names: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.gemini_configured and self.tavily_configured and not self.errors


class Settings(BaseSettings):
    """Typed runtime configuration loaded strictly from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=resolve_env_files(),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    _resolved_env_files: tuple[Path, ...] = PrivateAttr(default_factory=resolve_env_files)

    def __init__(self, **values: object) -> None:
        env_override = values.get("_env_file")
        super().__init__(**values)
        if isinstance(env_override, (str, Path)):
            self._resolved_env_files = (Path(env_override).resolve(),)
        elif isinstance(env_override, (tuple, list)):
            self._resolved_env_files = tuple(Path(p).resolve() for p in env_override)
        else:
            self._resolved_env_files = resolve_env_files()

    # Application
    APP_NAME: str = "VeritasAI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Security
    SECRET_KEY: str = ""

    # Database
    DATABASE_URL: str = "sqlite:///./veritasai.db"

    # External API keys (never exposed via API)
    GEMINI_API_KEY: str = ""
    TAVILY_API_KEY: str = ""

    # Gemini Client Configuration
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    GEMINI_TIMEOUT_SECONDS: float = 30.0
    GEMINI_MAX_RETRIES: int = 3

    # Tavily Client Configuration
    TAVILY_API_URL: str = "https://api.tavily.com/search"
    TAVILY_TIMEOUT_SECONDS: float = 15.0
    TAVILY_MAX_RETRIES: int = 3
    TAVILY_DEFAULT_MAX_RESULTS: int = 5
    TAVILY_DEFAULT_SEARCH_DEPTH: str = "basic"

    # Retry Backoff Configuration
    RETRY_BASE_DELAY_SECONDS: float = 0.5
    RETRY_MAX_DELAY_SECONDS: float = 8.0

    # CORS
    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        """Accept either a JSON array string, comma-separated string, or list."""
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        raise ValueError("CORS_ORIGINS must be a comma-separated string or JSON list.")

    @property
    def gemini_configured(self) -> bool:
        """Return True if GEMINI_API_KEY is present and passes format validation."""
        return validate_api_key_format("GEMINI_API_KEY", self.GEMINI_API_KEY) is None

    @property
    def tavily_configured(self) -> bool:
        """Return True if TAVILY_API_KEY is present and passes format validation."""
        return validate_api_key_format("TAVILY_API_KEY", self.TAVILY_API_KEY) is None


def check_configuration(
    settings: Settings | None = None,
    *,
    env_files: tuple[Path, ...] | None = None,
    cwd: Path | None = None,
) -> ConfigurationStatus:
    """Run a secret-free configuration self-check covering .env discovery and API keys."""
    working_dir = (cwd or Path.cwd()).resolve()
    loaded_settings = settings or get_settings()
    searched = (
        env_files
        if env_files is not None
        else getattr(loaded_settings, "_resolved_env_files", resolve_env_files(working_dir))
    )
    existing = find_existing_env_files(searched)
    resolved_env = str(existing[-1]) if existing else None

    declared_keys, invalid_names = inspect_env_file_keys(existing)

    errors: list[str] = []
    warnings: list[str] = []

    if not existing:
        errors.append(".env file not found")

    if invalid_names:
        warnings.append(f"Invalid key names in .env: {', '.join(invalid_names)}")

    for key_name in REQUIRED_API_KEY_NAMES:
        raw_val = getattr(loaded_settings, key_name, "")
        in_env_or_os = key_name in declared_keys or key_name in os.environ
        if not raw_val and not in_env_or_os:
            errors.append(f"{key_name} missing")
            continue
        if not raw_val.strip():
            errors.append(f"{key_name}: Empty API key")
            continue
        fmt_error = validate_api_key_format(key_name, raw_val)
        if fmt_error:
            errors.append(fmt_error)

    return ConfigurationStatus(
        env_found=bool(existing),
        resolved_env_path=resolved_env,
        searched_env_paths=[str(p) for p in searched],
        cwd=str(working_dir),
        settings_loaded=True,
        gemini_configured=loaded_settings.gemini_configured,
        tavily_configured=loaded_settings.tavily_configured,
        gemini_masked=mask_api_key(loaded_settings.GEMINI_API_KEY),
        tavily_masked=mask_api_key(loaded_settings.TAVILY_API_KEY),
        invalid_key_names=invalid_names,
        errors=list(dict.fromkeys(errors)),
        warnings=warnings,
    )


def validate_startup_configuration(
    settings: Settings | None = None,
    *,
    env_files: tuple[Path, ...] | None = None,
    cwd: Path | None = None,
) -> ConfigurationStatus:
    """Log clear startup diagnostics and configuration errors without exposing secrets."""
    status = check_configuration(settings, env_files=env_files, cwd=cwd)

    if status.env_found:
        logger.info(
            "config_env_status",
            status="✓ .env loaded",
            resolved_env_path=status.resolved_env_path,
            cwd=status.cwd,
        )
    else:
        logger.error(
            "config_env_status",
            status="✗ .env file not found",
            searched_env_paths=status.searched_env_paths,
            cwd=status.cwd,
        )

    if status.invalid_key_names:
        logger.warning(
            "config_invalid_key_names",
            invalid_key_names=status.invalid_key_names,
        )

    if status.gemini_configured:
        logger.info(
            "config_gemini_status",
            status="✓ Gemini key detected",
            key_preview=status.gemini_masked,
        )
    else:
        logger.error(
            "config_gemini_status",
            status="✗ Gemini key missing",
            errors=[e for e in status.errors if "GEMINI_API_KEY" in e or ".env" in e],
        )

    if status.tavily_configured:
        logger.info(
            "config_tavily_status",
            status="✓ Tavily key detected",
            key_preview=status.tavily_masked,
        )
    else:
        logger.error(
            "config_tavily_status",
            status="✗ Tavily key missing",
            errors=[e for e in status.errors if "TAVILY_API_KEY" in e or ".env" in e],
        )

    return status


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance (respects dynamically resolved .env files)."""
    env_files = resolve_env_files()
    return Settings(_env_file=env_files)
