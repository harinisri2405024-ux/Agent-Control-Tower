"""Pydantic schemas for centralized logging, agent monitoring, and heartbeats."""

from datetime import datetime, timezone
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

LogLevelLiteral = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

ACCEPTED_EVENT_STATUSES: tuple[str, ...] = (
    "idle",
    "queued",
    "pending",
    "started",
    "running",
    "in_progress",
    "paused",
    "blocked",
    "waiting_approval",
    "completed",
    "failed",
    "error",
    "stopped",
    "cancelled",
)

ACCEPTED_EVENT_TYPES: tuple[str, ...] = (
    "agent.registered",
    "agent.started",
    "agent.progress",
    "agent.completed",
    "agent.failed",
    "agent.paused",
    "agent.resumed",
    "agent.stopped",
    "agent.heartbeat",
    "agent.heartbeat_stale",
    "task.assigned",
    "task.started",
    "task.progress",
    "task.completed",
    "task.failed",
    "task.blocked",
    "workflow.started",
    "workflow.completed",
    "workflow.failed",
    "dependency.blocked",
    "agent_registered",
    "agent_started",
    "agent_progress",
    "agent_completed",
    "agent_failed",
    "agent_paused",
    "agent_resumed",
    "agent_stopped",
    "agent_heartbeat",
    "agent_heartbeat_stale",
    "task_assigned",
    "task_started",
    "task_progress",
    "task_completed",
    "task_failed",
    "task_blocked",
    "workflow_started",
    "workflow_completed",
    "workflow_failed",
    "dependency_blocked",
    "error",
)


class LogIngestItem(BaseModel):
    """Normalized log ingestion payload from an agent or subsystem."""

    agent_id: uuid.UUID | None = None
    workflow_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    execution_id: uuid.UUID | None = None
    level: str = Field(default="INFO")
    source: str = Field(default="system", min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=10000)
    context_data: dict[str, Any] = Field(default_factory=dict)
    logged_at: datetime | None = None

    @field_validator("level")
    @classmethod
    def normalize_level(cls, value: str) -> str:
        upper = value.strip().upper()
        alias = {"WARN": "WARNING", "ERR": "ERROR", "FATAL": "CRITICAL"}.get(upper, upper)
        if alias not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("Log level must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL.")
        return alias


class LogBatchIngestRequest(BaseModel):
    """Ingest one or more normalized log entries."""

    logs: list[LogIngestItem] = Field(..., min_length=1, max_length=200)


class LogRead(BaseModel):
    """Persisted centralized log record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workflow_id: uuid.UUID | None
    agent_id: uuid.UUID | None
    task_id: uuid.UUID | None
    execution_id: uuid.UUID | None
    level: str
    source: str
    message: str
    context_data: dict[str, Any]
    logged_at: datetime
    created_at: datetime


class LogListResponse(BaseModel):
    """Paginated centralized logs response."""

    items: list[LogRead]
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)


class AgentEventRead(BaseModel):
    """Persisted lifecycle event record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID | None
    workflow_id: uuid.UUID | None
    event_type: str
    severity: str
    payload: dict[str, Any]
    occurred_at: datetime
    created_at: datetime


class AgentEventCreate(BaseModel):
    """Nine-field external agent event payload submitted by the AI Agent Communication Layer."""

    agent_id: str = Field(..., min_length=1, max_length=150, examples=["coding"])
    task_id: str | None = Field(default=None, max_length=150, examples=["task-101"])
    workflow_id: str | None = Field(default=None, max_length=150, examples=["fintech"])
    status: str = Field(..., min_length=1, max_length=32, examples=["running"])
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: str = Field(..., min_length=2, max_length=64, examples=["agent.started"])
    message: str = Field(default="", max_length=10000, examples=["Coding Agent started execution"])
    error: str | None = Field(default=None, max_length=5000, examples=[None])
    dependencies: list[str] = Field(default_factory=list, examples=[["architecture-design"]])

    @field_validator("agent_id")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        return value.strip()

    @field_validator("task_id", "workflow_id", "error", mode="before")
    @classmethod
    def normalize_optional_str(cls, value: Any) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in ACCEPTED_EVENT_STATUSES:
            raise ValueError(
                f"Unsupported status '{value}'. Accepted values: {list(ACCEPTED_EVENT_STATUSES)}"
            )
        return normalized

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in ACCEPTED_EVENT_TYPES:
            raise ValueError(
                f"Unsupported event_type '{value}'. Accepted values: {list(ACCEPTED_EVENT_TYPES)}"
            )
        return normalized

    @field_validator("dependencies", mode="before")
    @classmethod
    def normalize_dependencies(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("dependencies must be a list of strings.")


class AgentEventIngestResponse(BaseModel):
    """Response returned after persisting and broadcasting an ingested agent event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID | None
    reported_agent_id: str
    task_id: str | None
    workflow_id: uuid.UUID | None
    reported_workflow_id: str | None
    status: str
    event_type: str
    severity: str
    message: str
    error: str | None
    dependencies: list[str]
    occurred_at: datetime
    created_at: datetime


class AgentEventListResponse(BaseModel):
    """Paginated lifecycle events response."""

    items: list[AgentEventRead]
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)


class CurrentTaskSnapshot(BaseModel):
    """Summary of an agent's current or most recent task."""

    task_id: uuid.UUID
    workflow_id: uuid.UUID
    title: str
    status: str
    progress_percent: int = Field(default=0, ge=0, le=100)


class AgentMonitoringSnapshot(BaseModel):
    """Comprehensive real-time monitoring metrics for a single agent."""

    agent_id: uuid.UUID
    slug: str
    name: str
    framework: str
    role: str
    is_active: bool
    online_status: Literal["online", "offline", "stale"]
    status: str
    task_progress: int = Field(default=0, ge=0, le=100)
    current_task: CurrentTaskSnapshot | None = None
    execution_duration_ms: int | None = None
    last_heartbeat_at: datetime | None = None
    heartbeat_age_seconds: float | None = None
    is_stale: bool = False
    total_executions: int = Field(default=0, ge=0)
    successful_executions: int = Field(default=0, ge=0)
    failed_executions: int = Field(default=0, ge=0)


class AgentMonitoringListResponse(BaseModel):
    """Aggregated monitoring snapshot across all agents."""

    items: list[AgentMonitoringSnapshot]
    total: int = Field(..., ge=0)
    online_count: int = Field(default=0, ge=0)
    offline_count: int = Field(default=0, ge=0)
    stale_count: int = Field(default=0, ge=0)
    checked_at: datetime


class HeartbeatRequest(BaseModel):
    """Heartbeat ping reported by a running or idle agent."""

    status: str | None = Field(default=None, max_length=32)
    task_progress: int | None = Field(default=None, ge=0, le=100)
    details: dict[str, Any] = Field(default_factory=dict)


class HeartbeatResponse(BaseModel):
    """Response confirming recorded heartbeat."""

    agent_id: uuid.UUID
    slug: str
    online_status: Literal["online", "offline", "stale"]
    status: str
    last_heartbeat_at: datetime


class StaleHeartbeatSweepResponse(BaseModel):
    """Result of scanning for stale or disconnected agents."""

    stale_threshold_seconds: int
    checked_at: datetime
    stale_agents: list[AgentMonitoringSnapshot]
    offline_agents: list[AgentMonitoringSnapshot]
