"""Application configuration loaded from environment variables and .env files."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, field_validator


class ConfigurationError(ValueError):
    """Raised when required application configuration is missing or invalid."""


def _parse_bool(value: Optional[str], default: bool) -> bool:
    """Parse boolean environment variable strings consistently."""
    if value is None or not value.strip():
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"Invalid boolean configuration value: {value!r}")


def _clean_optional_str(value: Optional[str]) -> Optional[str]:
    """Convert blank strings to None and strip surrounding whitespace."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _resolve_endpoint_url(base_url: str, path: str) -> str:
    """Resolve a relative endpoint path against base_url, or return an absolute URL."""
    cleaned_path = path.strip()
    if cleaned_path.startswith(("http://", "https://")):
        return cleaned_path
    base = base_url.rstrip("/")
    normalized_path = f"/{cleaned_path.lstrip('/')}" if cleaned_path else ""
    return f"{base}{normalized_path}"


class AppConfig(BaseModel):
    """Reusable configuration for Agent Control Tower agents."""

    nvidia_api_key: Optional[SecretStr] = Field(
        default=None,
        description="NVIDIA API key for Nemotron endpoints.",
    )
    nvidia_model: str = Field(
        default="nvidia/nemotron-3.5-bolt-e4b",
        description="Default NVIDIA Nemotron model identifier.",
    )
    nvidia_base_url: Optional[str] = Field(
        default=None,
        description="Optional override for the NVIDIA API base URL.",
    )
    nvidia_temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0,
        description="Default sampling temperature for Nemotron requests.",
    )
    nvidia_max_tokens: int = Field(
        default=2048,
        gt=0,
        description="Default max tokens for Nemotron responses.",
    )

    control_tower_base_url: str = Field(
        default="http://localhost:8000",
        description="Configurable base URL for the Control Tower backend.",
    )
    control_tower_events_path: str = Field(
        default="/events",
        description="Configurable endpoint path or URL for Control Tower event delivery.",
    )
    control_tower_timeout_seconds: float = Field(
        default=10.0,
        gt=0.0,
        description="HTTP timeout in seconds when reporting events.",
    )
    control_tower_events_enabled: bool = Field(
        default=True,
        description="Enable or disable outgoing Control Tower event reporting.",
    )
    control_tower_usage_path: str = Field(
        default="/api/v1/usage",
        description="Configurable endpoint path or URL for Control Tower token usage delivery.",
    )
    control_tower_usage_enabled: Optional[bool] = Field(
        default=None,
        description="Optional override to enable or disable outgoing token usage reporting.",
    )
    control_tower_api_key: Optional[SecretStr] = Field(
        default=None,
        description="Optional API key or bearer token for Control Tower authentication.",
    )
    control_tower_auth_header: Optional[str] = Field(
        default=None,
        description="Configurable HTTP header name used when Control Tower auth is enabled.",
    )
    control_tower_auth_scheme: Optional[str] = Field(
        default=None,
        description="Optional auth scheme prefix (for example 'Bearer') prepended to the token.",
    )
    control_tower_max_retries: int = Field(
        default=3,
        ge=0,
        description="Maximum number of retries for transient Control Tower delivery failures.",
    )
    control_tower_retry_delay_seconds: float = Field(
        default=0.5,
        ge=0.0,
        description="Delay in seconds between Control Tower event delivery retry attempts.",
    )

    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")

    @field_validator("nvidia_model", "control_tower_base_url", "app_env", "log_level")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Configuration string value must not be empty.")
        return stripped

    @field_validator(
        "nvidia_base_url",
        "control_tower_auth_header",
        "control_tower_auth_scheme",
        mode="before",
    )
    @classmethod
    def _normalize_optional_url(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_str(value)

    def build_control_tower_auth_headers(self) -> dict[str, str]:
        """Build optional Control Tower authentication headers from configuration."""
        if self.control_tower_api_key is None:
            return {}
        raw_key = self.control_tower_api_key.get_secret_value().strip()
        if not raw_key:
            return {}
        if not self.control_tower_auth_header:
            raise ConfigurationError(
                "CONTROL_TOWER_AUTH_HEADER must be set when CONTROL_TOWER_API_KEY is configured."
            )
        header_value = (
            f"{self.control_tower_auth_scheme} {raw_key}"
            if self.control_tower_auth_scheme
            else raw_key
        )
        return {self.control_tower_auth_header: header_value}

    @property
    def events_url(self) -> str:
        """Resolve the full Control Tower event reporting URL."""
        return _resolve_endpoint_url(
            self.control_tower_base_url, self.control_tower_events_path
        )

    @property
    def usage_url(self) -> str:
        """Resolve the full Control Tower token usage reporting URL."""
        return _resolve_endpoint_url(
            self.control_tower_base_url, self.control_tower_usage_path
        )

    @property
    def effective_usage_enabled(self) -> bool:
        """Return whether outgoing token usage reporting is enabled."""
        if self.control_tower_usage_enabled is not None:
            return self.control_tower_usage_enabled
        return self.control_tower_events_enabled

    def require_nvidia_api_key(self) -> str:
        """Return the raw NVIDIA API key or raise ConfigurationError if missing."""
        if self.nvidia_api_key is None:
            raise ConfigurationError(
                "NVIDIA_API_KEY is missing. Set it in your environment or .env file."
            )
        raw_key = self.nvidia_api_key.get_secret_value().strip()
        if not raw_key or raw_key == "your_nvidia_api_key_here":
            raise ConfigurationError(
                "NVIDIA_API_KEY is empty or still set to the placeholder value. "
                "Provide a valid API key in your environment or .env file."
            )
        return raw_key


def load_config(
    dotenv_path: Optional[str | Path] = None,
    override: bool = False,
) -> AppConfig:
    """Load environment variables from .env (if present) and build AppConfig."""
    if dotenv_path is not None:
        load_dotenv(dotenv_path=dotenv_path, override=override)
    else:
        load_dotenv(override=override)

    # langchain-nvidia-ai-endpoints reads NVIDIA_BASE_URL directly from os.environ
    # and rejects an empty string; remove blank values loaded from .env templates.
    if "NVIDIA_BASE_URL" in os.environ and not os.environ["NVIDIA_BASE_URL"].strip():
        os.environ.pop("NVIDIA_BASE_URL", None)

    raw_api_key = _clean_optional_str(os.getenv("NVIDIA_API_KEY"))
    raw_ct_api_key = _clean_optional_str(os.getenv("CONTROL_TOWER_API_KEY"))
    raw_usage_enabled = _clean_optional_str(os.getenv("CONTROL_TOWER_USAGE_ENABLED"))

    try:
        return AppConfig(
            nvidia_api_key=SecretStr(raw_api_key) if raw_api_key else None,
            nvidia_model=os.getenv("NVIDIA_MODEL") or "nvidia/nemotron-3.5-bolt-e4b",
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL"),
            nvidia_temperature=float(os.getenv("NVIDIA_TEMPERATURE") or 0.2),
            nvidia_max_tokens=int(os.getenv("NVIDIA_MAX_TOKENS") or 2048),
            control_tower_base_url=os.getenv("CONTROL_TOWER_BASE_URL") or "http://localhost:8000",
            control_tower_events_path=os.getenv("CONTROL_TOWER_EVENTS_PATH") or "/events",
            control_tower_timeout_seconds=float(
                os.getenv("CONTROL_TOWER_TIMEOUT_SECONDS") or 10.0
            ),
            control_tower_events_enabled=_parse_bool(
                os.getenv("CONTROL_TOWER_EVENTS_ENABLED"),
                default=True,
            ),
            control_tower_usage_path=os.getenv("CONTROL_TOWER_USAGE_PATH") or "/api/v1/usage",
            control_tower_usage_enabled=(
                _parse_bool(raw_usage_enabled, default=True)
                if raw_usage_enabled is not None
                else None
            ),
            control_tower_api_key=(
                SecretStr(raw_ct_api_key) if raw_ct_api_key else None
            ),
            control_tower_auth_header=os.getenv("CONTROL_TOWER_AUTH_HEADER"),
            control_tower_auth_scheme=os.getenv("CONTROL_TOWER_AUTH_SCHEME"),
            control_tower_max_retries=int(
                os.getenv("CONTROL_TOWER_MAX_RETRIES") or 3
            ),
            control_tower_retry_delay_seconds=float(
                os.getenv("CONTROL_TOWER_RETRY_DELAY_SECONDS") or 0.5
            ),
            app_env=os.getenv("APP_ENV") or "development",
            log_level=os.getenv("LOG_LEVEL") or "INFO",
        )
    except ValueError as exc:
        raise ConfigurationError(f"Invalid application configuration: {exc}") from exc


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    """Return the cached application configuration instance."""
    return load_config()
