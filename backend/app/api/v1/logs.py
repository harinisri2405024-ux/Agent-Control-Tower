"""Centralized logging and lifecycle event REST API endpoints."""

from datetime import datetime
from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_agent_api_key
from app.monitoring import MonitoringService
from app.repositories.agent_repository import AgentRepository
from app.repositories.monitoring_repository import MonitoringRepository
from app.schemas.common import ErrorResponse
from app.schemas.monitoring import (
    AgentEventCreate,
    AgentEventIngestResponse,
    AgentEventListResponse,
    LogBatchIngestRequest,
    LogListResponse,
    LogRead,
)
from app.services.agent_gateway import AgentIntegrationGateway
from app.websocket.manager import WebSocketConnectionManager

router = APIRouter(tags=["Monitoring & Logs"])


def get_monitoring_service(
    request: Request,
    db: Session = Depends(get_db),
) -> MonitoringService:
    """Resolve MonitoringService with DB repositories, gateway, and WebSocket manager."""
    settings = getattr(request.app.state, "settings", None)
    threshold = settings.HEARTBEAT_STALE_SECONDS if settings is not None else 60
    gateway: AgentIntegrationGateway = request.app.state.agent_gateway
    ws_manager: WebSocketConnectionManager | None = getattr(request.app.state, "ws_manager", None)
    return MonitoringService(
        monitoring_repo=MonitoringRepository(db),
        agent_repo=AgentRepository(db),
        gateway=gateway,
        ws_manager=ws_manager,
        stale_threshold_seconds=threshold,
    )


@router.post(
    "/logs",
    response_model=list[LogRead],
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Normalized Agent Logs",
    description="Normalize and persist one or more agent/system logs in PostgreSQL and stream them to WebSocket subscribers.",
    responses={
        404: {"model": ErrorResponse, "description": "Referenced agent, workflow, or task not found"},
        422: {"model": ErrorResponse, "description": "Invalid log level or payload"},
    },
)
async def ingest_logs(
    payload: LogBatchIngestRequest,
    service: MonitoringService = Depends(get_monitoring_service),
) -> list[LogRead]:
    """Ingest and broadcast normalized log entries."""
    return await service.ingest_logs(payload.logs)


@router.get(
    "/logs",
    response_model=LogListResponse,
    summary="Query Centralized Logs",
    description="Retrieve centralized logs filtered by agent, workflow, task, level, source, time range, or search text.",
    responses={422: {"model": ErrorResponse, "description": "Validation error"}},
)
async def list_logs(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    agent_id: Annotated[uuid.UUID | None, Query(description="Filter by agent UUID")] = None,
    workflow_id: Annotated[uuid.UUID | None, Query(description="Filter by workflow UUID")] = None,
    task_id: Annotated[uuid.UUID | None, Query(description="Filter by task UUID")] = None,
    level: Annotated[str | None, Query(description="Filter by log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)")] = None,
    source: Annotated[str | None, Query(description="Filter by log source")] = None,
    start_time: Annotated[datetime | None, Query(description="Filter logs at or after ISO-8601 timestamp")] = None,
    end_time: Annotated[datetime | None, Query(description="Filter logs at or before ISO-8601 timestamp")] = None,
    q: Annotated[str | None, Query(description="Search log message or source")] = None,
    service: MonitoringService = Depends(get_monitoring_service),
) -> LogListResponse:
    """List centralized logs with filtering and pagination."""
    return service.list_logs(
        limit=limit,
        offset=offset,
        agent_id=agent_id,
        workflow_id=workflow_id,
        task_id=task_id,
        level=level,
        source=source,
        start_time=start_time,
        end_time=end_time,
        search=q,
    )


@router.post(
    "/events",
    response_model=AgentEventIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Agent Event (9-Field Communication Contract)",
    description=(
        "Receive a 9-field agent lifecycle event (`agent_id`, `task_id`, `workflow_id`, `status`, "
        "`timestamp`, `event_type`, `message`, `error`, `dependencies`), persist it in PostgreSQL, "
        "update matched agent status/heartbeat, and broadcast real-time updates over WebSockets. "
        "Enforces `X-API-Key` when `AGENT_API_KEY` is configured."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Invalid or missing X-API-Key header"},
        422: {"model": ErrorResponse, "description": "Invalid status, event_type, or payload"},
    },
)
async def ingest_event(
    payload: AgentEventCreate,
    _api_key: None = Depends(verify_agent_api_key),
    service: MonitoringService = Depends(get_monitoring_service),
) -> AgentEventIngestResponse:
    """Ingest and broadcast an external AI agent lifecycle event."""
    return await service.ingest_event(payload)


@router.get(
    "/events",
    response_model=AgentEventListResponse,
    summary="Query Agent Lifecycle Events",
    description="Retrieve chronological lifecycle events for timeline and audit views.",
    responses={422: {"model": ErrorResponse, "description": "Validation error"}},
)
async def list_events(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    agent_id: Annotated[uuid.UUID | None, Query()] = None,
    workflow_id: Annotated[uuid.UUID | None, Query()] = None,
    event_type: Annotated[str | None, Query()] = None,
    severity: Annotated[str | None, Query()] = None,
    start_time: Annotated[datetime | None, Query()] = None,
    end_time: Annotated[datetime | None, Query()] = None,
    service: MonitoringService = Depends(get_monitoring_service),
) -> AgentEventListResponse:
    """List chronological agent lifecycle events."""
    return service.list_events(
        limit=limit,
        offset=offset,
        agent_id=agent_id,
        workflow_id=workflow_id,
        event_type=event_type,
        severity=severity,
        start_time=start_time,
        end_time=end_time,
    )
