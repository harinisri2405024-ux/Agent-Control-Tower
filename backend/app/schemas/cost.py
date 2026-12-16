"""Pydantic schemas for Cost Monitoring and Analytics APIs."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field, field_validator, model_validator


class CostRecordRead(BaseModel):
    """Detailed cost record including token breakdown, execution duration, and pricing provenance."""

    id: uuid.UUID
    workflow_id: uuid.UUID | None
    agent_id: uuid.UUID | None
    agent_slug: str | None = None
    agent_name: str | None = None
    task_id: uuid.UUID | None
    execution_id: uuid.UUID | None
    model_name: str
    provider: str
    cost_type: str
    pricing_source: str
    pricing_config: dict[str, Any]
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: Decimal
    duration_ms: int | None = None
    recorded_at: datetime
    created_at: datetime


class CostListResponse(BaseModel):
    """Paginated cost records response."""

    items: list[CostRecordRead]
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)


class AgentCostSummary(BaseModel):
    """Aggregated cost, token, duration, and cost-per-task metrics for an agent."""

    agent_id: uuid.UUID | None
    agent_slug: str | None = None
    agent_name: str
    provider: str | None = None
    executions_count: int = Field(..., ge=0)
    tasks_count: int = Field(..., ge=0)
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)
    total_cost_usd: Decimal
    simulated_cost_usd: Decimal
    reported_cost_usd: Decimal
    cost_per_task_usd: Decimal
    total_duration_ms: int = Field(..., ge=0)
    avg_duration_ms: float = Field(..., ge=0.0)
    share_percent: float = Field(..., ge=0.0)


class AgentCostListResponse(BaseModel):
    """Agent-wise cost aggregation response."""

    items: list[AgentCostSummary]
    total_cost_usd: Decimal
    total_tokens: int = Field(..., ge=0)


class WorkflowCostSummary(BaseModel):
    """Aggregated cost, token, duration, and cost-per-task metrics for a workflow."""

    workflow_id: uuid.UUID | None
    project_key: str | None = None
    project_name: str | None = None
    workflow_name: str
    executions_count: int = Field(..., ge=0)
    tasks_count: int = Field(..., ge=0)
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)
    total_cost_usd: Decimal
    simulated_cost_usd: Decimal
    reported_cost_usd: Decimal
    cost_per_task_usd: Decimal
    total_duration_ms: int = Field(..., ge=0)
    avg_duration_ms: float = Field(..., ge=0.0)
    share_percent: float = Field(..., ge=0.0)


class WorkflowCostListResponse(BaseModel):
    """Workflow-wise cost aggregation response."""

    items: list[WorkflowCostSummary]
    total_cost_usd: Decimal
    total_tokens: int = Field(..., ge=0)


class CostTrendPoint(BaseModel):
    """Time-bucketed cost and token trend data point."""

    bucket: str
    executions_count: int = Field(..., ge=0)
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)
    total_cost_usd: Decimal
    simulated_cost_usd: Decimal
    reported_cost_usd: Decimal


class CostSummaryResponse(BaseModel):
    """Overall cost summary distinguishing simulated vs reported/configured spend with trends."""

    start_time: datetime | None = None
    end_time: datetime | None = None
    granularity: Literal["hour", "day"] = "day"
    executions_count: int = Field(..., ge=0)
    tasks_count: int = Field(..., ge=0)
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)
    total_cost_usd: Decimal
    simulated_cost_usd: Decimal
    reported_cost_usd: Decimal
    configured_cost_usd: Decimal
    avg_cost_per_task_usd: Decimal
    total_duration_ms: int = Field(..., ge=0)
    avg_duration_ms: float = Field(..., ge=0.0)
    highest_cost_agent: AgentCostSummary | None = None
    trends: list[CostTrendPoint] = Field(default_factory=list)


class UsageIngestRequest(BaseModel):
    """Nine-field token usage payload submitted by standalone AI agents."""

    usage_id: str = Field(..., min_length=1, max_length=150, examples=["usage-7b9d4c2a-1"])
    agent_id: str = Field(..., min_length=1, max_length=150, examples=["requirement_agent"])
    task_id: str | None = Field(default=None, max_length=150, examples=["task-101"])
    workflow_id: str | None = Field(default=None, max_length=150, examples=["wf-101"])
    model_name: str = Field(..., min_length=1, max_length=100, examples=["nvidia/nemotron-3.5-bolt-e4b"])
    input_tokens: int = Field(..., ge=0, examples=[842])
    output_tokens: int = Field(..., ge=0, examples=[519])
    total_tokens: int | None = Field(default=None, ge=0, examples=[1361])
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("usage_id", "agent_id", "model_name")
    @classmethod
    def _validate_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned

    @field_validator("task_id", "workflow_id", mode="before")
    @classmethod
    def _normalize_optional_text(cls, value: Any) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    @field_validator("timestamp")
    @classmethod
    def _normalize_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def _fill_total_tokens(self) -> "UsageIngestRequest":
        if self.total_tokens is None:
            self.total_tokens = self.input_tokens + self.output_tokens
        return self


class UsageIngestResponse(BaseModel):
    """Response returned after ingesting or deduplicating a standalone token usage record."""

    id: uuid.UUID
    usage_id: str
    agent_id: uuid.UUID | None
    reported_agent_id: str
    task_id: uuid.UUID | None
    reported_task_id: str | None
    workflow_id: uuid.UUID | None
    reported_workflow_id: str | None
    model_name: str
    provider: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: Decimal
    cost_type: str
    pricing_source: str
    recorded_at: datetime
    created_at: datetime
    deduplicated: bool = False


class AnalyticsOverviewResponse(BaseModel):
    """Unified Control Tower overview combining workflow KPIs, reliability, and cost analytics."""

    total_projects: int = Field(..., ge=0)
    total_workflows: int = Field(..., ge=0)
    active_workflows: int = Field(..., ge=0)
    completed_workflows: int = Field(..., ge=0)
    total_agents: int = Field(..., ge=0)
    active_agents: int = Field(..., ge=0)
    unresolved_failures: int = Field(..., ge=0)
    pending_approvals: int = Field(..., ge=0)
    total_executions: int = Field(..., ge=0)
    successful_executions: int = Field(..., ge=0)
    failed_executions: int = Field(..., ge=0)
    success_rate_percent: float = Field(..., ge=0.0)
    cost_summary: CostSummaryResponse
