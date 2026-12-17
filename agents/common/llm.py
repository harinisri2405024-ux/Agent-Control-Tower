"""Reusable NVIDIA Nemotron LLM configuration and shared client helpers via LangChain."""

from __future__ import annotations

import hashlib
import logging
import threading
from typing import Any, Optional

from langchain_nvidia_ai_endpoints import ChatNVIDIA
from pydantic import BaseModel, Field, model_validator

from agents.common.config import AppConfig, ConfigurationError, get_config

logger = logging.getLogger(__name__)

_SHARED_CLIENT_LOCK = threading.Lock()
_SHARED_LLM_CLIENTS: dict[tuple[Any, ...], ChatNVIDIA] = {}


class TokenUsage(BaseModel):
    """Normalized token usage counts extracted from an LLM response."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    model_name: str = Field(min_length=1)

    @model_validator(mode="after")
    def _normalize_total(self) -> "TokenUsage":
        if self.total_tokens == 0 and (self.input_tokens > 0 or self.output_tokens > 0):
            self.total_tokens = self.input_tokens + self.output_tokens
        return self


def _coerce_non_negative_int(value: Any) -> Optional[int]:
    """Parse an integer token count while rejecting booleans and invalid values."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    return None


def _parse_usage_mapping(
    mapping: Any,
    *,
    input_key: str,
    output_key: str,
    total_key: str,
    model_name: str,
) -> Optional[TokenUsage]:
    """Parse a usage dictionary requiring valid input and output token counts."""
    if not isinstance(mapping, dict):
        return None

    input_tokens = _coerce_non_negative_int(mapping.get(input_key))
    output_tokens = _coerce_non_negative_int(mapping.get(output_key))
    if input_tokens is None or output_tokens is None:
        return None

    total_tokens = _coerce_non_negative_int(mapping.get(total_key))
    resolved_total = (
        total_tokens if total_tokens is not None else (input_tokens + output_tokens)
    )
    return TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=resolved_total,
        model_name=model_name,
    )


def extract_token_usage(
    response: Any,
    default_model: str = "",
) -> Optional[TokenUsage]:
    """Extract actual token usage from AIMessage.usage_metadata or token_usage fallback."""
    usage_meta = getattr(response, "usage_metadata", None)
    resp_meta = getattr(response, "response_metadata", None)
    resp_meta_dict = resp_meta if isinstance(resp_meta, dict) else {}

    model_raw = resp_meta_dict.get("model_name")
    model_name = (
        model_raw.strip()
        if isinstance(model_raw, str) and model_raw.strip()
        else (default_model.strip() or "unknown")
    )

    primary = _parse_usage_mapping(
        usage_meta,
        input_key="input_tokens",
        output_key="output_tokens",
        total_key="total_tokens",
        model_name=model_name,
    )
    if primary is not None:
        return primary

    return _parse_usage_mapping(
        resp_meta_dict.get("token_usage"),
        input_key="prompt_tokens",
        output_key="completion_tokens",
        total_key="total_tokens",
        model_name=model_name,
    )


class LLMClientError(RuntimeError):
    """Raised when the NVIDIA Nemotron LLM client fails to initialize or respond."""


class LLMConfig(BaseModel):
    """Optional parameter overrides for a shared NVIDIA Nemotron configuration."""

    model: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    max_completion_tokens: Optional[int] = Field(default=None, gt=0)
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    base_url: Optional[str] = None
    timeout: Optional[float] = Field(default=None, gt=0.0)


def build_llm_kwargs(
    config: Optional[AppConfig] = None,
    llm_config: Optional[LLMConfig] = None,
) -> dict[str, Any]:
    """Resolve effective ChatNVIDIA constructor parameters from AppConfig and overrides."""
    resolved_config = config or get_config()
    api_key = resolved_config.require_nvidia_api_key()
    overrides = llm_config or LLMConfig()

    kwargs: dict[str, Any] = {
        "model": overrides.model or resolved_config.nvidia_model,
        "nvidia_api_key": api_key,
        "temperature": (
            overrides.temperature
            if overrides.temperature is not None
            else resolved_config.nvidia_temperature
        ),
        "max_completion_tokens": (
            overrides.max_completion_tokens
            if overrides.max_completion_tokens is not None
            else resolved_config.nvidia_max_tokens
        ),
    }

    base_url = overrides.base_url or resolved_config.nvidia_base_url
    if base_url:
        kwargs["base_url"] = base_url
    if overrides.top_p is not None:
        kwargs["top_p"] = overrides.top_p
    if overrides.timeout is not None:
        kwargs["timeout"] = overrides.timeout

    return kwargs


def _cache_key_from_kwargs(kwargs: dict[str, Any]) -> tuple[Any, ...]:
    """Build a hashable cache key without storing the raw API key in memory keys."""
    key_digest = hashlib.sha256(kwargs["nvidia_api_key"].encode("utf-8")).hexdigest()
    return (
        kwargs["model"],
        kwargs.get("base_url"),
        kwargs["temperature"],
        kwargs["max_completion_tokens"],
        kwargs.get("top_p"),
        kwargs.get("timeout"),
        key_digest,
    )


def create_llm_client(
    config: Optional[AppConfig] = None,
    llm_config: Optional[LLMConfig] = None,
) -> ChatNVIDIA:
    """Create a configured ChatNVIDIA client for NVIDIA Nemotron endpoints."""
    kwargs = build_llm_kwargs(config=config, llm_config=llm_config)
    model_name = kwargs["model"]

    try:
        return ChatNVIDIA(**kwargs)
    except ConfigurationError:
        raise
    except Exception as exc:
        logger.error("Failed to initialize ChatNVIDIA for model %s: %s", model_name, exc)
        raise LLMClientError(
            f"Failed to initialize NVIDIA Nemotron client for model '{model_name}': {exc}"
        ) from exc


def get_shared_llm_client(
    config: Optional[AppConfig] = None,
    llm_config: Optional[LLMConfig] = None,
) -> ChatNVIDIA:
    """Return a shared, reusable ChatNVIDIA client for the configured Nemotron model."""
    kwargs = build_llm_kwargs(config=config, llm_config=llm_config)
    cache_key = _cache_key_from_kwargs(kwargs)

    with _SHARED_CLIENT_LOCK:
        client = _SHARED_LLM_CLIENTS.get(cache_key)
        if client is None:
            client = create_llm_client(config=config, llm_config=llm_config)
            _SHARED_LLM_CLIENTS[cache_key] = client
        return client


def clear_shared_llm_cache() -> None:
    """Clear cached shared ChatNVIDIA client instances."""
    with _SHARED_CLIENT_LOCK:
        _SHARED_LLM_CLIENTS.clear()


def invoke_llm(client: Any, messages: Any) -> Any:
    """Invoke a LangChain LLM client with unified API/connection error handling."""
    try:
        return client.invoke(messages)
    except Exception as exc:
        logger.error("NVIDIA Nemotron invocation failed: %s", exc)
        raise LLMClientError(
            f"NVIDIA Nemotron API request failed: {exc}"
        ) from exc


def verify_llm_connection(
    config: Optional[AppConfig] = None,
    llm_config: Optional[LLMConfig] = None,
    prompt: str = "Reply briefly to confirm NVIDIA Nemotron connectivity.",
) -> str:
    """Verify live NVIDIA Nemotron connectivity using the shared client."""
    client = get_shared_llm_client(config=config, llm_config=llm_config)
    response = invoke_llm(client, prompt)
    content = getattr(response, "content", response)
    return content if isinstance(content, str) else str(content)


def _main() -> int:
    """CLI entry point for verifying live NVIDIA Nemotron connectivity."""
    from agents.common.config import load_config

    try:
        config = load_config()
        reply = verify_llm_connection(config=config)
    except ConfigurationError as exc:
        print(f"Configuration required: {exc}")
        print(
            "Copy .env.example to .env and set NVIDIA_API_KEY before running live verification."
        )
        return 1
    except LLMClientError as exc:
        print(f"NVIDIA Nemotron connectivity failed: {exc}")
        return 1

    print(f"NVIDIA Nemotron connectivity succeeded (model: {config.nvidia_model}).")
    print(f"Model response: {reply}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
