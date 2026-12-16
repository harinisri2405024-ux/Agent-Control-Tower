"""Cost analytics, aggregation, and trend-reporting service."""

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Literal
import uuid

from app.integrations.agents import AgentExecutionState, AgentFramework, AgentRuntimeStatus, TokenUsage
from app.monitoring.cost_calculator import CostCalculatorService
from app.repositories.agent_repository import AgentRepository
from app.repositories.cost_repository import CostRepository
from app.repositories.monitoring_repository import MonitoringRepository
from app.schemas.cost import (
    AgentCostListResponse,
    AgentCostSummary,
    AnalyticsOverviewResponse,
    CostListResponse,
    CostRecordRead,
    CostSummaryResponse,
    CostTrendPoint,
    UsageIngestRequest,
    UsageIngestResponse,
    WorkflowCostListResponse,
    WorkflowCostSummary,
)


def _q6(val: Decimal | int | float | str) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.000001"))


def _bucket_key(dt: datetime, granularity: Literal["hour", "day"]) -> str:
    utc_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    if granularity == "hour":
        return utc_dt.strftime("%Y-%m-%dT%H:00:00Z")
    return utc_dt.strftime("%Y-%m-%d")


class CostAnalyticsService:
    """Computes cost breakdowns, trends, simulated vs reported splits, and KPIs."""

    def __init__(
        self,
        cost_repo: CostRepository,
        *,
        agent_repo: AgentRepository | None = None,
        monitoring_repo: MonitoringRepository | None = None,
        cost_calculator: CostCalculatorService | None = None,
    ) -> None:
        self.repo = cost_repo
        self.agent_repo = agent_repo or AgentRepository(cost_repo.db)
        self.monitoring_repo = monitoring_repo or MonitoringRepository(cost_repo.db)
        self.cost_calculator = cost_calculator or CostCalculatorService()

    @staticmethod
    def _to_usage_response(
        record,
        *,
        payload: UsageIngestRequest,
        deduplicated: bool,
    ) -> UsageIngestResponse:
        meta = dict(record.pricing_config or {})
        return UsageIngestResponse(
            id=record.id,
            usage_id=str(meta.get("usage_id") or payload.usage_id),
            agent_id=record.agent_id,
            reported_agent_id=str(meta.get("reported_agent_id") or payload.agent_id),
            task_id=record.task_id,
            reported_task_id=meta.get("reported_task_id", payload.task_id),
            workflow_id=record.workflow_id,
            reported_workflow_id=meta.get("reported_workflow_id", payload.workflow_id),
            model_name=record.model_name,
            provider=record.provider,
            input_tokens=record.prompt_tokens,
            output_tokens=record.completion_tokens,
            total_tokens=record.total_tokens,
            cost_usd=Decimal(str(record.cost_usd)),
            cost_type=record.cost_type,
            pricing_source=record.pricing_source,
            recorded_at=record.recorded_at,
            created_at=record.created_at,
            deduplicated=deduplicated,
        )

    def ingest_usage(self, payload: UsageIngestRequest) -> tuple[UsageIngestResponse, bool]:
        """Persist standalone token usage with usage_id deduplication and verified pricing."""
        existing = self.repo.get_by_usage_id(payload.usage_id)
        if existing is not None:
            return self._to_usage_response(existing, payload=payload, deduplicated=True), True

        agent = self.agent_repo.resolve_agent(payload.agent_id)
        workflow = (
            self.monitoring_repo.get_workflow_by_identifier(payload.workflow_id)
            if payload.workflow_id
            else None
        )
        task_uuid = self.repo.existing_task_id(payload.task_id)

        provider = agent.framework if agent is not None else AgentFramework.LANGCHAIN.value
        try:
            framework_enum = AgentFramework(provider)
        except ValueError:
            framework_enum = AgentFramework.LANGCHAIN

        resolved_total = (
            payload.total_tokens
            if payload.total_tokens is not None
            else (payload.input_tokens + payload.output_tokens)
        )
        state = AgentExecutionState(
            agent_id=payload.agent_id,
            agent_name=agent.name if agent is not None else payload.agent_id,
            framework=framework_enum,
            status=AgentRuntimeStatus.COMPLETED,
            task_id=payload.task_id,
            workflow_id=payload.workflow_id,
            token_usage=TokenUsage(
                prompt_tokens=payload.input_tokens,
                completion_tokens=payload.output_tokens,
                total_tokens=resolved_total,
                model_name=payload.model_name,
            ),
            estimated_cost=Decimal("0.000000"),
            cost_type="unconfigured",
            pricing_source="unconfigured_provider",
        )
        cost_attr = self.cost_calculator.resolve_execution_cost(provider=provider, state=state)
        stored_pricing_config = {
            **dict(cost_attr.pricing_config),
            "usage_id": payload.usage_id,
            "reported_agent_id": payload.agent_id,
            "reported_task_id": payload.task_id,
            "reported_workflow_id": payload.workflow_id,
        }

        row = self.repo.create_cost_record(
            workflow_id=workflow.id if workflow is not None else None,
            agent_id=agent.id if agent is not None else None,
            task_id=task_uuid,
            execution_id=None,
            model_name=payload.model_name,
            provider=provider,
            cost_type=cost_attr.cost_type,
            pricing_source=cost_attr.pricing_source,
            pricing_config=stored_pricing_config,
            prompt_tokens=payload.input_tokens,
            completion_tokens=payload.output_tokens,
            total_tokens=resolved_total,
            cost_usd=cost_attr.cost_usd,
            recorded_at=payload.timestamp,
        )
        return self._to_usage_response(row, payload=payload, deduplicated=False), False

    def list_costs(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        task_id: uuid.UUID | None = None,
        provider: str | None = None,
        cost_type: str | None = None,
    ) -> CostListResponse:
        rows, total = self.repo.list_cost_records(
            limit=limit,
            offset=offset,
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            workflow_id=workflow_id,
            task_id=task_id,
            provider=provider,
            cost_type=cost_type,
        )
        return CostListResponse(
            items=[CostRecordRead(**r) for r in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def get_agent_costs(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        workflow_id: uuid.UUID | None = None,
        cost_type: str | None = None,
    ) -> AgentCostListResponse:
        rows = self.repo.aggregate_by_agent(
            start_time=start_time,
            end_time=end_time,
            workflow_id=workflow_id,
            cost_type=cost_type,
        )
        grand_cost = sum((_q6(r["total_cost_usd"]) for r in rows), Decimal("0.000000"))
        grand_tokens = sum(int(r["total_tokens"]) for r in rows)

        summaries: list[AgentCostSummary] = []
        for r in rows:
            cost = _q6(r["total_cost_usd"])
            executions = int(r["executions_count"])
            tasks_count = int(r["distinct_tasks"] or executions)
            cost_per_task = (cost / Decimal(tasks_count)).quantize(Decimal("0.000001")) if tasks_count > 0 else Decimal("0.000000")
            share = round(float(cost / grand_cost) * 100.0, 2) if grand_cost > 0 else 0.0
            summaries.append(
                AgentCostSummary(
                    agent_id=r["agent_id"],
                    agent_slug=r["agent_slug"],
                    agent_name=r["agent_name"] or "Unassigned Agent",
                    provider=r["provider"],
                    executions_count=executions,
                    tasks_count=tasks_count,
                    prompt_tokens=int(r["prompt_tokens"]),
                    completion_tokens=int(r["completion_tokens"]),
                    total_tokens=int(r["total_tokens"]),
                    total_cost_usd=cost,
                    simulated_cost_usd=_q6(r["simulated_cost_usd"]),
                    reported_cost_usd=_q6(r["reported_cost_usd"]),
                    cost_per_task_usd=cost_per_task,
                    total_duration_ms=int(r["total_duration_ms"]),
                    avg_duration_ms=round(float(r["avg_duration_ms"]), 2),
                    share_percent=share,
                )
            )
        return AgentCostListResponse(
            items=summaries,
            total_cost_usd=grand_cost,
            total_tokens=grand_tokens,
        )

    def get_workflow_costs(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        cost_type: str | None = None,
    ) -> WorkflowCostListResponse:
        rows = self.repo.aggregate_by_workflow(
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            cost_type=cost_type,
        )
        grand_cost = sum((_q6(r["total_cost_usd"]) for r in rows), Decimal("0.000000"))
        grand_tokens = sum(int(r["total_tokens"]) for r in rows)

        summaries: list[WorkflowCostSummary] = []
        for r in rows:
            cost = _q6(r["total_cost_usd"])
            executions = int(r["executions_count"])
            tasks_count = int(r["distinct_tasks"] or executions)
            cost_per_task = (cost / Decimal(tasks_count)).quantize(Decimal("0.000001")) if tasks_count > 0 else Decimal("0.000000")
            share = round(float(cost / grand_cost) * 100.0, 2) if grand_cost > 0 else 0.0
            summaries.append(
                WorkflowCostSummary(
                    workflow_id=r["workflow_id"],
                    project_key=r["project_key"],
                    project_name=r["project_name"],
                    workflow_name=r["workflow_name"] or "Standalone Agent Executions",
                    executions_count=executions,
                    tasks_count=tasks_count,
                    prompt_tokens=int(r["prompt_tokens"]),
                    completion_tokens=int(r["completion_tokens"]),
                    total_tokens=int(r["total_tokens"]),
                    total_cost_usd=cost,
                    simulated_cost_usd=_q6(r["simulated_cost_usd"]),
                    reported_cost_usd=_q6(r["reported_cost_usd"]),
                    cost_per_task_usd=cost_per_task,
                    total_duration_ms=int(r["total_duration_ms"]),
                    avg_duration_ms=round(float(r["avg_duration_ms"]), 2),
                    share_percent=share,
                )
            )
        return WorkflowCostListResponse(
            items=summaries,
            total_cost_usd=grand_cost,
            total_tokens=grand_tokens,
        )

    def get_cost_summary(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        cost_type: str | None = None,
        granularity: Literal["hour", "day"] = "day",
    ) -> CostSummaryResponse:
        rows = self.repo.fetch_records_for_trends(
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            workflow_id=workflow_id,
            cost_type=cost_type,
        )

        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        total_cost = Decimal("0.000000")
        simulated_cost = Decimal("0.000000")
        reported_cost = Decimal("0.000000")
        configured_cost = Decimal("0.000000")
        total_duration_ms = 0
        duration_samples = 0
        distinct_tasks: set[uuid.UUID] = set()

        buckets: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "executions_count": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "total_cost_usd": Decimal("0.000000"),
                "simulated_cost_usd": Decimal("0.000000"),
                "reported_cost_usd": Decimal("0.000000"),
            }
        )

        for r in rows:
            cost = _q6(r["cost_usd"])
            ctype = r["cost_type"]
            prompt_tokens += int(r["prompt_tokens"])
            completion_tokens += int(r["completion_tokens"])
            total_tokens += int(r["total_tokens"])
            total_cost += cost

            if ctype == "simulated":
                simulated_cost += cost
            elif ctype == "reported":
                reported_cost += cost
            elif ctype == "configured":
                configured_cost += cost

            if r["task_id"] is not None:
                distinct_tasks.add(r["task_id"])
            if r["duration_ms"] is not None:
                total_duration_ms += int(r["duration_ms"])
                duration_samples += 1

            bkey = _bucket_key(r["recorded_at"], granularity)
            b = buckets[bkey]
            b["executions_count"] += 1
            b["prompt_tokens"] += int(r["prompt_tokens"])
            b["completion_tokens"] += int(r["completion_tokens"])
            b["total_tokens"] += int(r["total_tokens"])
            b["total_cost_usd"] += cost
            if ctype == "simulated":
                b["simulated_cost_usd"] += cost
            elif ctype == "reported":
                b["reported_cost_usd"] += cost

        executions_count = len(rows)
        tasks_count = len(distinct_tasks) or executions_count
        avg_cost_per_task = (
            (total_cost / Decimal(tasks_count)).quantize(Decimal("0.000001"))
            if tasks_count > 0
            else Decimal("0.000000")
        )
        avg_duration = round(total_duration_ms / duration_samples, 2) if duration_samples > 0 else 0.0

        agent_costs = self.get_agent_costs(
            start_time=start_time,
            end_time=end_time,
            workflow_id=workflow_id,
            cost_type=cost_type,
        )
        highest_agent = agent_costs.items[0] if agent_costs.items else None

        trends = [
            CostTrendPoint(bucket=k, **buckets[k])
            for k in sorted(buckets.keys())
        ]

        return CostSummaryResponse(
            start_time=start_time,
            end_time=end_time,
            granularity=granularity,
            executions_count=executions_count,
            tasks_count=tasks_count,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            total_cost_usd=total_cost,
            simulated_cost_usd=simulated_cost,
            reported_cost_usd=reported_cost,
            configured_cost_usd=configured_cost,
            avg_cost_per_task_usd=avg_cost_per_task,
            total_duration_ms=total_duration_ms,
            avg_duration_ms=avg_duration,
            highest_cost_agent=highest_agent,
            trends=trends,
        )

    def get_analytics_overview(
        self,
        *,
        project_key: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        granularity: Literal["hour", "day"] = "day",
    ) -> AnalyticsOverviewResponse:
        kpis = self.repo.get_control_tower_kpis(project_key=project_key)
        total_exec = kpis["total_executions"]
        success_rate = (
            round((kpis["successful_executions"] / total_exec) * 100.0, 2)
            if total_exec > 0
            else 0.0
        )
        cost_summary = self.get_cost_summary(
            start_time=start_time,
            end_time=end_time,
            granularity=granularity,
        )
        return AnalyticsOverviewResponse(
            **kpis,
            success_rate_percent=success_rate,
            cost_summary=cost_summary,
        )
