"""Configurable HTTPX client for reporting agent lifecycle events to Control Tower."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Optional

import httpx
from pydantic import BaseModel, Field, field_validator

from agents.common.config import AppConfig, get_config

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """Supported agent lifecycle event types."""

    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"


class AgentEvent(BaseModel):
    """Common agent event schema aligned with the project implementation plan."""

    agent_id: str
    task_id: str
    workflow_id: Optional[str] = None
    status: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: EventType
    message: str = ""
    error: Optional[str] = None
    dependencies: list[str] = Field(default_factory=list)

    @field_validator("agent_id", "task_id", "status")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field must not be empty.")
        return stripped


class ReportResult(BaseModel):
    """Outcome of attempting to emit an event to the Control Tower."""

    delivered: bool
    event: AgentEvent
    endpoint_url: Optional[str] = None
    status_code: Optional[int] = None
    error: Optional[str] = None
    attempts: int = 1


class EventReporter:
    """Reusable HTTPX-based sync/async reporter for Control Tower agent events."""

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        endpoint_url: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        enabled: Optional[bool] = None,
        max_retries: Optional[int] = None,
        retry_delay_seconds: Optional[float] = None,
        headers: Optional[dict[str, str]] = None,
        client: Optional[httpx.Client] = None,
        async_client: Optional[httpx.AsyncClient] = None,
        payload_serializer: Optional[Callable[[AgentEvent], dict[str, Any]]] = None,
    ) -> None:
        resolved_config = config or get_config()
        self.endpoint_url = endpoint_url or resolved_config.events_url
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else resolved_config.control_tower_timeout_seconds
        )
        self.enabled = (
            enabled
            if enabled is not None
            else resolved_config.control_tower_events_enabled
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else resolved_config.control_tower_max_retries
        )
        self.retry_delay_seconds = (
            retry_delay_seconds
            if retry_delay_seconds is not None
            else resolved_config.control_tower_retry_delay_seconds
        )
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0.")
        if self.retry_delay_seconds < 0.0:
            raise ValueError("retry_delay_seconds must be >= 0.0.")

        merged_headers: dict[str, str] = {"Content-Type": "application/json"}
        merged_headers.update(resolved_config.build_control_tower_auth_headers())
        if headers:
            merged_headers.update(headers)
        self.headers = merged_headers

        self._client = client
        self._owns_client = client is None
        self._async_client = async_client
        self._owns_async_client = async_client is None
        self._payload_serializer = payload_serializer

    def close(self) -> None:
        """Close the internally managed synchronous HTTPX client, if any."""
        if self._owns_client and self._client is not None:
            self._client.close()
            self._client = None

    async def aclose(self) -> None:
        """Close the internally managed asynchronous HTTPX client, if any."""
        if self._owns_async_client and self._async_client is not None:
            await self._async_client.aclose()
            self._async_client = None

    def __enter__(self) -> "EventReporter":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    async def __aenter__(self) -> "EventReporter":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.aclose()

    def build_event(
        self,
        *,
        agent_id: str,
        task_id: str,
        event_type: EventType | str,
        status: str,
        workflow_id: Optional[str] = None,
        message: str = "",
        error: Optional[str] = None,
        dependencies: Optional[list[str]] = None,
        timestamp: Optional[datetime] = None,
    ) -> AgentEvent:
        """Construct and validate an AgentEvent using the common schema."""
        resolved_type = (
            event_type if isinstance(event_type, EventType) else EventType(event_type)
        )
        return AgentEvent(
            agent_id=agent_id,
            task_id=task_id,
            workflow_id=workflow_id,
            status=status,
            timestamp=timestamp or datetime.now(timezone.utc),
            event_type=resolved_type,
            message=message,
            error=error,
            dependencies=list(dependencies) if dependencies else [],
        )

    def serialize_event(self, event: AgentEvent) -> dict[str, Any]:
        """Serialize an AgentEvent into a JSON-compatible dictionary."""
        if self._payload_serializer is not None:
            return self._payload_serializer(event)
        return event.model_dump(mode="json")

    def report(self, event: AgentEvent) -> ReportResult:
        """Synchronously send an AgentEvent with retries for transient failures."""
        if not self.enabled:
            return self._build_disabled_result(event)

        payload = self.serialize_event(event)
        client = self._get_or_create_client()
        total_attempts = 1 + self.max_retries

        for attempt in range(1, total_attempts + 1):
            try:
                response = client.post(
                    self.endpoint_url,
                    json=payload,
                    headers=self.headers,
                    timeout=self.timeout_seconds,
                )
                response.raise_for_status()
                return ReportResult(
                    delivered=True,
                    event=event,
                    endpoint_url=self.endpoint_url,
                    status_code=response.status_code,
                    attempts=attempt,
                )
            except httpx.HTTPStatusError as exc:
                should_retry, result = self._handle_http_status_error(
                    exc, event, attempt, total_attempts
                )
            except httpx.RequestError as exc:
                should_retry, result = self._handle_request_error(
                    exc, event, attempt, total_attempts
                )

            if not should_retry:
                assert result is not None
                return result
            if self.retry_delay_seconds > 0:
                time.sleep(self.retry_delay_seconds)

        raise RuntimeError("Unreachable retry loop state in EventReporter.report")

    async def report_async(self, event: AgentEvent) -> ReportResult:
        """Asynchronously send an AgentEvent with retries for transient failures."""
        if not self.enabled:
            return self._build_disabled_result(event)

        payload = self.serialize_event(event)
        async_client = self._get_or_create_async_client()
        total_attempts = 1 + self.max_retries

        for attempt in range(1, total_attempts + 1):
            try:
                response = await async_client.post(
                    self.endpoint_url,
                    json=payload,
                    headers=self.headers,
                    timeout=self.timeout_seconds,
                )
                response.raise_for_status()
                return ReportResult(
                    delivered=True,
                    event=event,
                    endpoint_url=self.endpoint_url,
                    status_code=response.status_code,
                    attempts=attempt,
                )
            except httpx.HTTPStatusError as exc:
                should_retry, result = self._handle_http_status_error(
                    exc, event, attempt, total_attempts
                )
            except httpx.RequestError as exc:
                should_retry, result = self._handle_request_error(
                    exc, event, attempt, total_attempts
                )

            if not should_retry:
                assert result is not None
                return result
            if self.retry_delay_seconds > 0:
                await asyncio.sleep(self.retry_delay_seconds)

        raise RuntimeError("Unreachable retry loop state in EventReporter.report_async")

    def report_task_started(
        self,
        *,
        agent_id: str,
        task_id: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution started.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and synchronously report a task_started event."""
        return self.report(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_STARTED,
                status="started",
                message=message,
                dependencies=dependencies,
            )
        )

    def report_task_completed(
        self,
        *,
        agent_id: str,
        task_id: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution completed.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and synchronously report a task_completed event."""
        return self.report(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_COMPLETED,
                status="completed",
                message=message,
                dependencies=dependencies,
            )
        )

    def report_task_failed(
        self,
        *,
        agent_id: str,
        task_id: str,
        error: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution failed.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and synchronously report a task_failed event."""
        return self.report(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_FAILED,
                status="failed",
                message=message,
                error=error,
                dependencies=dependencies,
            )
        )

    async def report_task_started_async(
        self,
        *,
        agent_id: str,
        task_id: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution started.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and asynchronously report a task_started event."""
        return await self.report_async(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_STARTED,
                status="started",
                message=message,
                dependencies=dependencies,
            )
        )

    async def report_task_completed_async(
        self,
        *,
        agent_id: str,
        task_id: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution completed.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and asynchronously report a task_completed event."""
        return await self.report_async(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_COMPLETED,
                status="completed",
                message=message,
                dependencies=dependencies,
            )
        )

    async def report_task_failed_async(
        self,
        *,
        agent_id: str,
        task_id: str,
        error: str,
        workflow_id: Optional[str] = None,
        message: str = "Task execution failed.",
        dependencies: Optional[list[str]] = None,
    ) -> ReportResult:
        """Build and asynchronously report a task_failed event."""
        return await self.report_async(
            self.build_event(
                agent_id=agent_id,
                task_id=task_id,
                workflow_id=workflow_id,
                event_type=EventType.TASK_FAILED,
                status="failed",
                message=message,
                error=error,
                dependencies=dependencies,
            )
        )

    @staticmethod
    def _is_retryable_status(status_code: int) -> bool:
        """Retry only transient HTTP 5xx server errors, never 4xx client errors."""
        return 500 <= status_code < 600

    def _build_disabled_result(self, event: AgentEvent) -> ReportResult:
        logger.debug(
            "Event reporting disabled; skipping %s for task %s",
            event.event_type.value,
            event.task_id,
        )
        return ReportResult(
            delivered=False,
            event=event,
            endpoint_url=self.endpoint_url,
            error="Event reporting is disabled.",
            attempts=0,
        )

    def _handle_http_status_error(
        self,
        exc: httpx.HTTPStatusError,
        event: AgentEvent,
        attempt: int,
        total_attempts: int,
    ) -> tuple[bool, Optional[ReportResult]]:
        status_code = exc.response.status_code
        error_msg = (
            f"Control Tower returned HTTP {status_code} for {event.event_type.value}"
        )
        should_retry = self._is_retryable_status(status_code) and attempt < total_attempts
        if should_retry:
            logger.warning(
                "%s (attempt %d/%d); retrying: %s",
                error_msg,
                attempt,
                total_attempts,
                exc,
            )
            return True, None

        logger.warning("%s: %s", error_msg, exc)
        return False, ReportResult(
            delivered=False,
            event=event,
            endpoint_url=self.endpoint_url,
            status_code=status_code,
            error=error_msg,
            attempts=attempt,
        )

    def _handle_request_error(
        self,
        exc: httpx.RequestError,
        event: AgentEvent,
        attempt: int,
        total_attempts: int,
    ) -> tuple[bool, Optional[ReportResult]]:
        error_msg = f"Failed to connect to Control Tower at {self.endpoint_url}: {exc}"
        should_retry = attempt < total_attempts
        if should_retry:
            logger.warning(
                "%s (attempt %d/%d); retrying",
                error_msg,
                attempt,
                total_attempts,
            )
            return True, None

        logger.warning(error_msg)
        return False, ReportResult(
            delivered=False,
            event=event,
            endpoint_url=self.endpoint_url,
            error=error_msg,
            attempts=attempt,
        )

    def _get_or_create_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout_seconds)
        return self._client

    def _get_or_create_async_client(self) -> httpx.AsyncClient:
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(timeout=self.timeout_seconds)
        return self._async_client
