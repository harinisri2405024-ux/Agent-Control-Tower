"""Framework integration adapters connecting Agent-Control-Tower Agents 1-3 to NEXUS backend."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import os
from pathlib import Path
import sys
import time
from typing import Any

from app.integrations.agents.base import BaseAgentAdapter
from app.integrations.agents.contract import (
    AgentEventMessage,
    AgentExecutionState,
    AgentFramework,
    AgentHealthStatus,
    AgentLogEntry,
    AgentRegistrationPayload,
    AgentRuntimeStatus,
    AgentTaskRequest,
    TokenUsage,
)
from app.integrations.agents.registry import AgentAdapterRegistry

BACKEND_DIR = Path(__file__).resolve().parents[3]
DEFAULT_AGENT_CONTROL_TOWER_DIR = BACKEND_DIR.parent / "Agent-Control-Tower"


def ensure_agent_control_tower_importable(
    agent_control_tower_dir: Path | str | None = None,
) -> Path:
    """Append Agent-Control-Tower and its isolated .venv site-packages to sys.path if present."""
    root = (
        Path(agent_control_tower_dir).resolve()
        if agent_control_tower_dir
        else DEFAULT_AGENT_CONTROL_TOWER_DIR.resolve()
    )
    if str(root) not in sys.path:
        sys.path.append(str(root))

    venv_site = root / ".venv" / "Lib" / "site-packages"
    if venv_site.exists() and str(venv_site) not in sys.path:
        sys.path.append(str(venv_site))
    return root


@dataclass(frozen=True)
class RealAgentSpec:
    """Metadata mapping between backend slugs and Agent-Control-Tower agent modules."""

    slug: str
    agent_id: str
    agent_name: str
    role: str
    description: str
    capabilities: tuple[str, ...]
    module_path: str
    class_name: str


REAL_AGENT_SPECS: dict[str, RealAgentSpec] = {
    "requirement-analysis": RealAgentSpec(
        slug="requirement-analysis",
        agent_id="requirement_agent",
        agent_name="Requirement Analysis Agent",
        role="requirement_analysis",
        description=(
            "Analyzes client software requirements using shared NVIDIA Nemotron "
            "and generates a structured Software Requirements Specification (SRS)."
        ),
        capabilities=(
            "analyze_requirements",
            "parse_user_stories",
            "extract_acceptance_criteria",
        ),
        module_path="agents.requirement_agent.agent",
        class_name="RequirementAnalysisAgent",
    ),
    "project-planning": RealAgentSpec(
        slug="project-planning",
        agent_id="planning_agent",
        agent_name="Project Planning Agent",
        role="project_planning",
        description=(
            "Transforms a structured SRS into a dependency-validated Project Plan "
            "using the shared NVIDIA Nemotron model."
        ),
        capabilities=(
            "generate_project_plan",
            "estimate_milestones",
            "build_sprint_dag",
        ),
        module_path="agents.planning_agent.agent",
        class_name="ProjectPlanningAgent",
    ),
    "architecture-design": RealAgentSpec(
        slug="architecture-design",
        agent_id="architecture_agent",
        agent_name="Architecture Design Agent",
        role="architecture_design",
        description=(
            "Designs system architecture, database schemas, REST APIs, and Mermaid "
            "diagrams from an SRS and Project Plan via shared NVIDIA Nemotron."
        ),
        capabilities=(
            "generate_architecture",
            "define_api_contracts",
            "design_data_topology",
        ),
        module_path="agents.architecture_agent.agent",
        class_name="ArchitectureDesignAgent",
    ),
}

REAL_AGENT_SLUGS: frozenset[str] = frozenset(REAL_AGENT_SPECS.keys())


def _build_safe_agent_config(root: Path):
    """Build AppConfig anchored to Agent-Control-Tower/.env when present (avoids parent traversal)."""
    ensure_agent_control_tower_importable(root)
    from agents.common.config import AppConfig, load_config

    dotenv_file = root / ".env"
    if dotenv_file.exists():
        return load_config(dotenv_path=dotenv_file, override=False)

    raw_api_key = (os.getenv("NVIDIA_API_KEY") or "").strip() or None
    raw_ct_key = (os.getenv("CONTROL_TOWER_API_KEY") or "").strip() or None
    return AppConfig(
        nvidia_api_key=raw_api_key,
        nvidia_model=os.getenv("NVIDIA_MODEL") or "nvidia/nemotron-3.5-bolt-e4b",
        nvidia_base_url=(os.getenv("NVIDIA_BASE_URL") or "").strip() or None,
        nvidia_temperature=float(os.getenv("NVIDIA_TEMPERATURE") or 0.2),
        nvidia_max_tokens=int(os.getenv("NVIDIA_MAX_TOKENS") or 2048),
        control_tower_base_url=os.getenv("CONTROL_TOWER_BASE_URL") or "http://127.0.0.1:8000",
        control_tower_events_path=os.getenv("CONTROL_TOWER_EVENTS_PATH") or "/api/v1/events",
        control_tower_events_enabled=(
            (os.getenv("CONTROL_TOWER_EVENTS_ENABLED") or "true").strip().lower()
            in {"1", "true", "yes", "on"}
        ),
        control_tower_api_key=raw_ct_key,
        control_tower_auth_header=(os.getenv("CONTROL_TOWER_AUTH_HEADER") or "").strip() or None,
        control_tower_auth_scheme=(os.getenv("CONTROL_TOWER_AUTH_SCHEME") or "").strip() or None,
    )


class AgentControlTowerAgentAdapter(BaseAgentAdapter):
    """Adapts an Agent-Control-Tower LangChain/Nemotron agent to BaseAgentAdapter."""

    def __init__(
        self,
        spec: RealAgentSpec,
        *,
        agent_control_tower_dir: Path | str | None = None,
        app_config: Any = None,
        llm: Any = None,
        httpx_client: Any = None,
        event_reporter_factory: Callable[..., Any] | None = None,
        timeout_seconds: float = 300.0,
        version: str = "1.0.0",
    ) -> None:
        self._spec = spec
        self._root = ensure_agent_control_tower_importable(agent_control_tower_dir)
        self._explicit_app_config = app_config
        self._explicit_llm = llm
        self._httpx_client = httpx_client
        self._event_reporter_factory = event_reporter_factory
        self._timeout_seconds = max(0.01, float(timeout_seconds))
        self._version = version
        self._stop_requested = False

        model_name = (
            app_config.nvidia_model
            if app_config is not None and hasattr(app_config, "nvidia_model")
            else "nvidia/nemotron-3.5-bolt-e4b"
        )
        self._state = AgentExecutionState(
            agent_id=spec.agent_id,
            agent_name=spec.agent_name,
            framework=AgentFramework.LANGCHAIN,
            status=AgentRuntimeStatus.IDLE,
            token_usage=TokenUsage(model_name=model_name),
            cost_type="unconfigured",
            pricing_source="unconfigured_provider",
        )

    @property
    def agent_id(self) -> str:
        return self._spec.agent_id

    @property
    def spec(self) -> RealAgentSpec:
        return self._spec

    def get_registration(self) -> AgentRegistrationPayload:
        return AgentRegistrationPayload(
            agent_id=self._spec.agent_id,
            slug=self._spec.slug,
            agent_name=self._spec.agent_name,
            framework=AgentFramework.LANGCHAIN,
            role=self._spec.role,
            description=self._spec.description,
            version=self._version,
            capabilities=list(self._spec.capabilities),
        )

    def _resolve_config(self):
        if self._explicit_app_config is not None:
            return self._explicit_app_config
        config = _build_safe_agent_config(self._root)
        # When invoked inside FastAPI without an external HTTP client/factory,
        # capture EventReporter events in-memory so AgentService/WorkflowService
        # persist them once without dead-localhost HTTP retries or duplicate rows.
        if (
            self._httpx_client is None
            and self._event_reporter_factory is None
            and getattr(config, "control_tower_events_enabled", False)
        ):
            return config.model_copy(update={"control_tower_events_enabled": False})
        return config

    def _resolve_agent_class(self):
        ensure_agent_control_tower_importable(self._root)
        module = __import__(self._spec.module_path, fromlist=[self._spec.class_name])
        return getattr(module, self._spec.class_name)

    def _make_recording_reporter(self, config: Any, captured: list[tuple[Any, Any]]):
        if self._event_reporter_factory is not None:
            return self._event_reporter_factory(config=config, captured=captured)

        ensure_agent_control_tower_importable(self._root)
        from agents.common.event_reporter import EventReporter

        class _BridgeEventReporter(EventReporter):
            def report(self, event):  # type: ignore[override]
                result = super().report(event)
                captured.append((event, result))
                return result

        return _BridgeEventReporter(config=config, client=self._httpx_client)

    @staticmethod
    def _to_backend_events(
        captured: list[tuple[Any, Any]],
    ) -> tuple[list[AgentEventMessage], list[AgentLogEntry]]:
        events: list[AgentEventMessage] = []
        logs: list[AgentLogEntry] = []
        for ev, rep_res in captured:
            ev_type = ev.event_type.value if hasattr(ev.event_type, "value") else str(ev.event_type)
            is_err = ev_type == "task_failed" or ev.status == "failed" or bool(ev.error)
            events.append(
                AgentEventMessage(
                    event_type=ev_type,
                    severity="error" if is_err else "info",
                    agent_id=ev.agent_id,
                    task_id=ev.task_id,
                    workflow_id=ev.workflow_id,
                    timestamp=ev.timestamp,
                    payload={
                        "reported_agent_id": ev.agent_id,
                        "task_id": ev.task_id,
                        "reported_workflow_id": ev.workflow_id,
                        "status": ev.status,
                        "message": ev.message,
                        "error": ev.error,
                        "dependencies": list(ev.dependencies),
                        "delivery_mode": (
                            "http"
                            if bool(getattr(rep_res, "delivered", False))
                            else "in_process"
                        ),
                        "http_delivered": bool(getattr(rep_res, "delivered", False)),
                        "http_status_code": getattr(rep_res, "status_code", None),
                    },
                )
            )
            logs.append(
                AgentLogEntry(
                    timestamp=ev.timestamp,
                    level="ERROR" if is_err else "INFO",
                    source=ev.agent_id,
                    message=ev.error or ev.message or ev_type,
                    context={
                        "event_type": ev_type,
                        "task_id": ev.task_id,
                        "workflow_id": ev.workflow_id,
                        "http_delivered": bool(getattr(rep_res, "delivered", False)),
                    },
                )
            )
        return events, logs

    async def start(self, request: AgentTaskRequest) -> AgentExecutionState:
        self._stop_requested = False
        started_at = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        config = self._resolve_config()
        model_name = getattr(config, "nvidia_model", "nvidia/nemotron-3.5-bolt-e4b")
        captured: list[tuple[Any, Any]] = []
        reporter = self._make_recording_reporter(config, captured)

        self._state = AgentExecutionState(
            agent_id=self._spec.agent_id,
            agent_name=self._spec.agent_name,
            framework=AgentFramework.LANGCHAIN,
            status=AgentRuntimeStatus.RUNNING,
            task_id=request.task_id,
            workflow_id=request.workflow_id,
            progress=10,
            started_at=started_at,
            token_usage=TokenUsage(model_name=model_name),
            cost_type="unconfigured",
            pricing_source="unconfigured_provider",
        )

        if request.simulate_failure:
            elapsed = round(time.perf_counter() - t0, 4)
            reason = request.failure_reason or "Failure simulation requested on adapter."
            reporter.report_task_failed(
                agent_id=self._spec.agent_id,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                message=f"{self._spec.agent_name} failed task {request.task_id}.",
                error=reason,
            )
            events, logs = self._to_backend_events(captured)
            self._state = AgentExecutionState(
                agent_id=self._spec.agent_id,
                agent_name=self._spec.agent_name,
                framework=AgentFramework.LANGCHAIN,
                status=AgentRuntimeStatus.FAILED,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                progress=self._state.progress,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc),
                execution_time=elapsed,
                token_usage=TokenUsage(model_name=model_name),
                cost_type="unconfigured",
                pricing_source="unconfigured_provider",
                error_message=reason,
                logs=logs,
                events=events,
            )
            return self._state

        def _invoke_agent_sync():
            agent_cls = self._resolve_agent_class()
            ensure_agent_control_tower_importable(self._root)
            from agents.common.base_agent import AgentInput

            agent_instance = agent_cls(
                config=config,
                llm=self._explicit_llm,
                event_reporter=reporter,
            )
            raw_deps = request.input_payload.get("dependencies")
            deps = [str(d) for d in raw_deps] if isinstance(raw_deps, list) else []
            agent_input = AgentInput(
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                payload=dict(request.input_payload),
                dependencies=deps,
            )
            try:
                return agent_instance.run(agent_input)
            finally:
                # Only close internally owned clients; leave injected shared httpx_client open.
                if self._httpx_client is None:
                    agent_instance.close()

        try:
            output = await asyncio.wait_for(
                asyncio.to_thread(_invoke_agent_sync),
                timeout=self._timeout_seconds,
            )
        except asyncio.TimeoutError:
            elapsed = round(time.perf_counter() - t0, 4)
            err = f"Agent execution timed out after {self._timeout_seconds}s."
            reporter.report_task_failed(
                agent_id=self._spec.agent_id,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                message=f"{self._spec.agent_name} timed out on task {request.task_id}.",
                error=err,
            )
            events, logs = self._to_backend_events(captured)
            self._state = AgentExecutionState(
                agent_id=self._spec.agent_id,
                agent_name=self._spec.agent_name,
                framework=AgentFramework.LANGCHAIN,
                status=AgentRuntimeStatus.FAILED,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                progress=self._state.progress,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc),
                execution_time=elapsed,
                token_usage=TokenUsage(model_name=model_name),
                cost_type="unconfigured",
                pricing_source="unconfigured_provider",
                error_message=err,
                logs=logs,
                events=events,
            )
            return self._state
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 4)
            err = f"{type(exc).__name__}: {exc}"
            reporter.report_task_failed(
                agent_id=self._spec.agent_id,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                message=f"{self._spec.agent_name} failed on task {request.task_id}.",
                error=err,
            )
            events, logs = self._to_backend_events(captured)
            self._state = AgentExecutionState(
                agent_id=self._spec.agent_id,
                agent_name=self._spec.agent_name,
                framework=AgentFramework.LANGCHAIN,
                status=AgentRuntimeStatus.FAILED,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                progress=self._state.progress,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc),
                execution_time=elapsed,
                token_usage=TokenUsage(model_name=model_name),
                cost_type="unconfigured",
                pricing_source="unconfigured_provider",
                error_message=err,
                logs=logs,
                events=events,
            )
            return self._state

        elapsed = round(time.perf_counter() - t0, 4)
        completed_at = datetime.now(timezone.utc)
        events, logs = self._to_backend_events(captured)

        if self._stop_requested:
            self._state = AgentExecutionState(
                agent_id=self._spec.agent_id,
                agent_name=self._spec.agent_name,
                framework=AgentFramework.LANGCHAIN,
                status=AgentRuntimeStatus.STOPPED,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                progress=self._state.progress,
                started_at=started_at,
                completed_at=completed_at,
                execution_time=elapsed,
                token_usage=TokenUsage(model_name=model_name),
                cost_type="unconfigured",
                pricing_source="unconfigured_provider",
                logs=logs,
                events=events,
            )
            return self._state

        if output.status == "failed":
            self._state = AgentExecutionState(
                agent_id=self._spec.agent_id,
                agent_name=self._spec.agent_name,
                framework=AgentFramework.LANGCHAIN,
                status=AgentRuntimeStatus.FAILED,
                task_id=request.task_id,
                workflow_id=request.workflow_id,
                progress=self._state.progress,
                started_at=started_at,
                completed_at=completed_at,
                execution_time=elapsed,
                token_usage=TokenUsage(model_name=model_name),
                cost_type="unconfigured",
                pricing_source="unconfigured_provider",
                error_message=output.error or output.message or "Agent execution failed.",
                output=dict(output.result) if output.result else None,
                logs=logs,
                events=events,
            )
            return self._state

        self._state = AgentExecutionState(
            agent_id=self._spec.agent_id,
            agent_name=self._spec.agent_name,
            framework=AgentFramework.LANGCHAIN,
            status=AgentRuntimeStatus.COMPLETED,
            task_id=request.task_id,
            workflow_id=request.workflow_id,
            progress=100,
            started_at=started_at,
            completed_at=completed_at,
            execution_time=elapsed,
            token_usage=TokenUsage(model_name=model_name),
            cost_type="unconfigured",
            pricing_source="unconfigured_provider",
            output=dict(output.result),
            logs=logs,
            events=events,
        )
        return self._state

    async def stop(self, task_id: str | None = None, reason: str | None = None) -> AgentExecutionState:
        self._stop_requested = True
        if self._state.status != AgentRuntimeStatus.STOPPED:
            self._state.status = AgentRuntimeStatus.STOPPED
            if self._state.completed_at is None:
                self._state.completed_at = datetime.now(timezone.utc)
            self._state.logs.append(
                AgentLogEntry(
                    level="WARNING",
                    source=self._spec.agent_id,
                    message=f"Stop requested{f': {reason}' if reason else '.'}",
                )
            )
            self._state.events.append(
                AgentEventMessage(
                    event_type="agent.stopped",
                    severity="warning",
                    agent_id=self._spec.agent_id,
                    task_id=task_id or self._state.task_id,
                    workflow_id=self._state.workflow_id,
                    payload={"reason": reason},
                )
            )
        return self._state

    async def get_status(self) -> AgentExecutionState:
        return self._state

    async def health_check(self) -> AgentHealthStatus:
        healthy = True
        details: dict[str, Any] = {
            "framework": AgentFramework.LANGCHAIN.value,
            "agent_control_tower_id": self._spec.agent_id,
        }
        try:
            self._resolve_agent_class()
            cfg = self._resolve_config()
            details["nvidia_model"] = getattr(cfg, "nvidia_model", None)
            has_key = False
            if getattr(cfg, "nvidia_api_key", None) is not None:
                raw = cfg.nvidia_api_key.get_secret_value().strip()
                has_key = bool(raw and raw != "your_nvidia_api_key_here")
            details["nvidia_api_key_configured"] = has_key
        except Exception as exc:
            healthy = False
            details["error"] = f"{type(exc).__name__}: {exc}"

        return AgentHealthStatus(
            agent_id=self._spec.agent_id,
            agent_name=self._spec.agent_name,
            framework=AgentFramework.LANGCHAIN,
            healthy=healthy,
            status=self._state.status,
            details=details,
        )


def create_real_agent_adapter(
    slug: str,
    *,
    agent_control_tower_dir: Path | str | None = None,
    app_config: Any = None,
    llm: Any = None,
    httpx_client: Any = None,
    timeout_seconds: float = 300.0,
) -> AgentControlTowerAgentAdapter | None:
    """Instantiate the real LangChain/Nemotron adapter for one of the first 3 agents."""
    spec = REAL_AGENT_SPECS.get(slug)
    if spec is None:
        return None
    return AgentControlTowerAgentAdapter(
        spec,
        agent_control_tower_dir=agent_control_tower_dir,
        app_config=app_config,
        llm=llm,
        httpx_client=httpx_client,
        timeout_seconds=timeout_seconds,
    )


def register_real_three_agents(
    registry: AgentAdapterRegistry,
    *,
    agent_control_tower_dir: Path | str | None = None,
    app_config: Any = None,
    llm: Any = None,
    httpx_client: Any = None,
    timeout_seconds: float = 300.0,
    replace: bool = True,
) -> list[AgentRegistrationPayload]:
    """Register Agents 1-3 via their real LangChain/Nemotron adapters without touching Agents 4-10."""
    registrations: list[AgentRegistrationPayload] = []
    for slug in ("requirement-analysis", "project-planning", "architecture-design"):
        adapter = create_real_agent_adapter(
            slug,
            agent_control_tower_dir=agent_control_tower_dir,
            app_config=app_config,
            llm=llm,
            httpx_client=httpx_client,
            timeout_seconds=timeout_seconds,
        )
        assert adapter is not None
        registrations.append(registry.register(adapter, replace=replace))
    return registrations
