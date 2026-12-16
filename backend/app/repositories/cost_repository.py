"""Repository for CostRecord queries, multi-dimensional aggregations, and analytics."""

from datetime import datetime
from decimal import Decimal
from typing import Any
import uuid

from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    Agent,
    AgentExecutionHistory,
    CostRecord,
    FailureRecord,
    HumanApprovalRequest,
    Task,
    Workflow,
)


class CostRepository:
    """Data-access layer for cost attribution, aggregations, and overview KPIs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_usage_id(self, usage_id: str) -> CostRecord | None:
        """Look up an existing CostRecord by external idempotency usage_id."""
        stmt = (
            select(CostRecord)
            .where(CostRecord.pricing_config["usage_id"].as_string() == usage_id)
            .limit(1)
        )
        return self.db.scalar(stmt)

    def existing_task_id(self, raw_task_id: str | None) -> uuid.UUID | None:
        """Return matching Task.id if raw_task_id is a valid existing Task UUID, else None."""
        if not raw_task_id:
            return None
        try:
            parsed = uuid.UUID(str(raw_task_id))
        except ValueError:
            return None
        return self.db.scalar(select(Task.id).where(Task.id == parsed))

    def create_cost_record(
        self,
        *,
        workflow_id: uuid.UUID | None,
        agent_id: uuid.UUID | None,
        task_id: uuid.UUID | None,
        execution_id: uuid.UUID | None,
        model_name: str,
        provider: str,
        cost_type: str,
        pricing_source: str,
        pricing_config: dict[str, Any],
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        cost_usd: Decimal,
        recorded_at: datetime,
    ) -> CostRecord:
        """Persist a new CostRecord row and refresh database-populated timestamps."""
        record = CostRecord(
            workflow_id=workflow_id,
            agent_id=agent_id,
            task_id=task_id,
            execution_id=execution_id,
            model_name=model_name,
            provider=provider,
            cost_type=cost_type,
            pricing_source=pricing_source,
            pricing_config=pricing_config,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            recorded_at=recorded_at,
        )
        self.db.add(record)
        self.db.flush()
        self.db.refresh(record)
        return record

    def _build_filters(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        task_id: uuid.UUID | None = None,
        provider: str | None = None,
        cost_type: str | None = None,
    ) -> list[Any]:
        filters: list[Any] = []
        if start_time is not None:
            filters.append(CostRecord.recorded_at >= start_time)
        if end_time is not None:
            filters.append(CostRecord.recorded_at <= end_time)
        if agent_id is not None:
            filters.append(CostRecord.agent_id == agent_id)
        if workflow_id is not None:
            filters.append(CostRecord.workflow_id == workflow_id)
        if task_id is not None:
            filters.append(CostRecord.task_id == task_id)
        if provider:
            filters.append(CostRecord.provider == provider.strip())
        if cost_type:
            filters.append(CostRecord.cost_type == cost_type.strip())
        return filters

    def list_cost_records(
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
    ) -> tuple[list[dict[str, Any]], int]:
        filters = self._build_filters(
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            workflow_id=workflow_id,
            task_id=task_id,
            provider=provider,
            cost_type=cost_type,
        )
        total = int(self.db.scalar(select(func.count(CostRecord.id)).where(*filters)) or 0)

        stmt = (
            select(
                CostRecord,
                Agent.slug.label("agent_slug"),
                Agent.name.label("agent_name"),
                AgentExecutionHistory.duration_ms.label("duration_ms"),
            )
            .outerjoin(Agent, CostRecord.agent_id == Agent.id)
            .outerjoin(
                AgentExecutionHistory,
                CostRecord.execution_id == AgentExecutionHistory.id,
            )
            .where(*filters)
            .order_by(CostRecord.recorded_at.desc(), CostRecord.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = self.db.execute(stmt).all()
        items = [
            {
                "id": row.CostRecord.id,
                "workflow_id": row.CostRecord.workflow_id,
                "agent_id": row.CostRecord.agent_id,
                "agent_slug": row.agent_slug,
                "agent_name": row.agent_name,
                "task_id": row.CostRecord.task_id,
                "execution_id": row.CostRecord.execution_id,
                "model_name": row.CostRecord.model_name,
                "provider": row.CostRecord.provider,
                "cost_type": row.CostRecord.cost_type,
                "pricing_source": row.CostRecord.pricing_source,
                "pricing_config": row.CostRecord.pricing_config,
                "prompt_tokens": row.CostRecord.prompt_tokens,
                "completion_tokens": row.CostRecord.completion_tokens,
                "total_tokens": row.CostRecord.total_tokens,
                "cost_usd": Decimal(str(row.CostRecord.cost_usd)),
                "duration_ms": row.duration_ms,
                "recorded_at": row.CostRecord.recorded_at,
                "created_at": row.CostRecord.created_at,
            }
            for row in rows
        ]
        return items, total

    def aggregate_by_agent(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        workflow_id: uuid.UUID | None = None,
        cost_type: str | None = None,
    ) -> list[dict[str, Any]]:
        filters = self._build_filters(
            start_time=start_time,
            end_time=end_time,
            workflow_id=workflow_id,
            cost_type=cost_type,
        )
        stmt = (
            select(
                CostRecord.agent_id,
                Agent.slug.label("agent_slug"),
                Agent.name.label("agent_name"),
                func.max(CostRecord.provider).label("provider"),
                func.count(CostRecord.id).label("executions_count"),
                func.count(distinct(CostRecord.task_id)).label("distinct_tasks"),
                func.coalesce(func.sum(CostRecord.prompt_tokens), 0).label("prompt_tokens"),
                func.coalesce(func.sum(CostRecord.completion_tokens), 0).label("completion_tokens"),
                func.coalesce(func.sum(CostRecord.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(CostRecord.cost_usd), 0).label("total_cost_usd"),
                func.coalesce(
                    func.sum(
                        case((CostRecord.cost_type == "simulated", CostRecord.cost_usd), else_=0)
                    ),
                    0,
                ).label("simulated_cost_usd"),
                func.coalesce(
                    func.sum(
                        case((CostRecord.cost_type == "reported", CostRecord.cost_usd), else_=0)
                    ),
                    0,
                ).label("reported_cost_usd"),
                func.coalesce(func.sum(AgentExecutionHistory.duration_ms), 0).label("total_duration_ms"),
                func.coalesce(func.avg(AgentExecutionHistory.duration_ms), 0).label("avg_duration_ms"),
            )
            .outerjoin(Agent, CostRecord.agent_id == Agent.id)
            .outerjoin(
                AgentExecutionHistory,
                CostRecord.execution_id == AgentExecutionHistory.id,
            )
            .where(*filters)
            .group_by(CostRecord.agent_id, Agent.slug, Agent.name)
            .order_by(func.sum(CostRecord.cost_usd).desc())
        )
        return [dict(row._mapping) for row in self.db.execute(stmt).all()]

    def aggregate_by_workflow(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        cost_type: str | None = None,
    ) -> list[dict[str, Any]]:
        filters = self._build_filters(
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            cost_type=cost_type,
        )
        stmt = (
            select(
                CostRecord.workflow_id,
                Workflow.project_key.label("project_key"),
                Workflow.project_name.label("project_name"),
                Workflow.name.label("workflow_name"),
                func.count(CostRecord.id).label("executions_count"),
                func.count(distinct(CostRecord.task_id)).label("distinct_tasks"),
                func.coalesce(func.sum(CostRecord.prompt_tokens), 0).label("prompt_tokens"),
                func.coalesce(func.sum(CostRecord.completion_tokens), 0).label("completion_tokens"),
                func.coalesce(func.sum(CostRecord.total_tokens), 0).label("total_tokens"),
                func.coalesce(func.sum(CostRecord.cost_usd), 0).label("total_cost_usd"),
                func.coalesce(
                    func.sum(
                        case((CostRecord.cost_type == "simulated", CostRecord.cost_usd), else_=0)
                    ),
                    0,
                ).label("simulated_cost_usd"),
                func.coalesce(
                    func.sum(
                        case((CostRecord.cost_type == "reported", CostRecord.cost_usd), else_=0)
                    ),
                    0,
                ).label("reported_cost_usd"),
                func.coalesce(func.sum(AgentExecutionHistory.duration_ms), 0).label("total_duration_ms"),
                func.coalesce(func.avg(AgentExecutionHistory.duration_ms), 0).label("avg_duration_ms"),
            )
            .outerjoin(Workflow, CostRecord.workflow_id == Workflow.id)
            .outerjoin(
                AgentExecutionHistory,
                CostRecord.execution_id == AgentExecutionHistory.id,
            )
            .where(*filters)
            .group_by(
                CostRecord.workflow_id,
                Workflow.project_key,
                Workflow.project_name,
                Workflow.name,
            )
            .order_by(func.sum(CostRecord.cost_usd).desc())
        )
        return [dict(row._mapping) for row in self.db.execute(stmt).all()]

    def fetch_records_for_trends(
        self,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        agent_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        cost_type: str | None = None,
    ) -> list[dict[str, Any]]:
        filters = self._build_filters(
            start_time=start_time,
            end_time=end_time,
            agent_id=agent_id,
            workflow_id=workflow_id,
            cost_type=cost_type,
        )
        stmt = (
            select(
                CostRecord.recorded_at,
                CostRecord.task_id,
                CostRecord.prompt_tokens,
                CostRecord.completion_tokens,
                CostRecord.total_tokens,
                CostRecord.cost_usd,
                CostRecord.cost_type,
                AgentExecutionHistory.duration_ms,
            )
            .outerjoin(
                AgentExecutionHistory,
                CostRecord.execution_id == AgentExecutionHistory.id,
            )
            .where(*filters)
            .order_by(CostRecord.recorded_at.asc())
        )
        return [dict(row._mapping) for row in self.db.execute(stmt).all()]

    def get_control_tower_kpis(
        self,
        *,
        project_key: str | None = None,
    ) -> dict[str, int]:
        wf_filters = [Workflow.project_key == project_key] if project_key else []
        total_projects = int(
            self.db.scalar(select(func.count(distinct(Workflow.project_key))).where(*wf_filters)) or 0
        )
        total_workflows = int(self.db.scalar(select(func.count(Workflow.id)).where(*wf_filters)) or 0)
        active_workflows = int(
            self.db.scalar(
                select(func.count(Workflow.id)).where(
                    *wf_filters,
                    Workflow.status.in_(["pending", "running", "paused"]),
                )
            )
            or 0
        )
        completed_workflows = int(
            self.db.scalar(
                select(func.count(Workflow.id)).where(*wf_filters, Workflow.status == "completed")
            )
            or 0
        )
        total_agents = int(self.db.scalar(select(func.count(Agent.id))) or 0)
        active_agents = int(
            self.db.scalar(select(func.count(Agent.id)).where(Agent.is_active.is_(True))) or 0
        )
        unresolved_failures = int(
            self.db.scalar(
                select(func.count(FailureRecord.id)).where(FailureRecord.is_resolved.is_(False))
            )
            or 0
        )
        pending_approvals = int(
            self.db.scalar(
                select(func.count(HumanApprovalRequest.id)).where(
                    HumanApprovalRequest.status == "pending"
                )
            )
            or 0
        )

        exec_row = self.db.execute(
            select(
                func.count(AgentExecutionHistory.id).label("total"),
                func.sum(
                    case((AgentExecutionHistory.status == "completed", 1), else_=0)
                ).label("successful"),
                func.sum(
                    case((AgentExecutionHistory.status == "failed", 1), else_=0)
                ).label("failed"),
            )
        ).one()

        return {
            "total_projects": total_projects,
            "total_workflows": total_workflows,
            "active_workflows": active_workflows,
            "completed_workflows": completed_workflows,
            "total_agents": total_agents,
            "active_agents": active_agents,
            "unresolved_failures": unresolved_failures,
            "pending_approvals": pending_approvals,
            "total_executions": int(exec_row.total or 0),
            "successful_executions": int(exec_row.successful or 0),
            "failed_executions": int(exec_row.failed or 0),
        }
