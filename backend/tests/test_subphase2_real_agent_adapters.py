"""Subphase 2 tests for Framework Integration Adapters wrapping Agents 1-3."""

import json
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx

from app.core.config import Settings
from app.core.database import clear_database_caches
from app.integrations.agents import (
    AgentAdapterRegistry,
    AgentFramework,
    AgentRuntimeStatus,
    AgentTaskRequest,
    create_real_agent_adapter,
    register_real_three_agents,
)
from app.integrations.agents.nemotron_adapter import ensure_agent_control_tower_importable
from app.integrations.agents.mock.agents import create_mock_adapter, register_default_mock_agents
from app.main import create_app
from app.orchestration import DEFAULT_SDLC_STAGES
from app.services.agent_gateway import AgentIntegrationGateway

BACKEND_DIR = Path(__file__).resolve().parents[1]
AGENT_TOWER_DIR = BACKEND_DIR.parent / "Agent-Control-Tower"


def _sample_srs_dict() -> dict[str, object]:
    return {
        "project_summary": "A web portal for employees to submit and approve travel expense claims.",
        "project_objectives": [
            "Digitize employee travel expense submissions.",
            "Enforce 48-hour manager review SLA.",
        ],
        "stakeholders_and_roles": [
            {"role": "Employee", "description": "Submits travel expense claims with receipts."},
            {"role": "Manager", "description": "Approves or rejects submitted claims."},
        ],
        "functional_requirements": [
            {
                "id": "FR-001",
                "title": "Expense Claim Submission",
                "description": "Authenticated employees shall submit travel expense claims with receipts.",
                "priority": "high",
                "source": "client_provided",
            },
            {
                "id": "FR-002",
                "title": "Manager Approval",
                "description": "Managers shall approve or reject claims within 48 hours.",
                "priority": "high",
                "source": "client_provided",
            },
        ],
        "non_functional_requirements": [
            {
                "id": "NFR-001",
                "category": "Security",
                "description": "Only authenticated employees shall access the portal.",
                "metric": "100% authenticated endpoints",
            }
        ],
        "system_constraints": ["Must be delivered as a web portal."],
        "assumptions": ["Enterprise SSO is available."],
        "project_risks": [
            {
                "id": "RSK-001",
                "description": "Large receipt uploads could slow claims.",
                "impact": "medium",
                "mitigation": "Validate file size and format.",
            }
        ],
        "acceptance_criteria": [
            {
                "id": "AC-001",
                "requirement_id": "FR-001",
                "criterion": "Authenticated employee submits claim with receipt.",
            }
        ],
        "missing_or_unclear_requirements": [],
        "clarification_questions": [],
        "clarification_needed": False,
    }


def _sample_plan_dict() -> dict[str, object]:
    return {
        "project_summary": "Phased delivery plan for the Internal Expense Approval Portal.",
        "tasks": [
            {
                "id": "TASK-001",
                "title": "Authentication & SSO Integration",
                "description": "Configure enterprise authentication and role guards.",
                "priority": "critical",
                "subtasks": [],
                "estimated_duration": "3 days (estimated)",
                "estimated_effort_hours": 24.0,
                "requirement_ids": ["NFR-001"],
            },
            {
                "id": "TASK-002",
                "title": "Expense Claim Submission & Approval API",
                "description": "Implement claim creation and manager review APIs.",
                "priority": "high",
                "subtasks": [],
                "estimated_duration": "5 days (estimated)",
                "estimated_effort_hours": 40.0,
                "requirement_ids": ["FR-001", "FR-002"],
            },
        ],
        "dependencies": [
            {
                "task_id": "TASK-002",
                "depends_on_task_id": "TASK-001",
                "dependency_type": "finish_to_start",
                "rationale": "Claims require authenticated employee identity.",
            }
        ],
        "milestones": [
            {
                "id": "MS-001",
                "name": "Core Auth & Claim Intake Ready",
                "description": "Authentication and submission flow functional.",
                "task_ids": ["TASK-001", "TASK-002"],
                "expected_completion_point": "After Week 2 (estimate)",
            }
        ],
        "resource_suggestions": [
            {
                "role": "Backend Engineer",
                "required_skills": ["Python", "FastAPI"],
                "suggested_allocation": "1 FTE (assumed)",
                "assigned_task_ids": ["TASK-001", "TASK-002"],
            }
        ],
        "estimated_timeline": {
            "total_estimated_duration": "2 weeks (estimated)",
            "is_estimate": True,
            "estimation_assumptions": ["Assumes sequential delivery."],
        },
        "planning_risks": [],
        "assumptions": ["Small dedicated engineering team."],
    }


def _sample_architecture_dict() -> dict[str, object]:
    return {
        "project_summary": "Modular web architecture for the Internal Expense Approval Portal.",
        "architecture_style": "Modular Monolith with REST API",
        "system_architecture": "Frontend SPA communicates over HTTPS with FastAPI + PostgreSQL.",
        "components": [
            {
                "id": "COMP-001",
                "name": "Expense API Service",
                "component_type": "backend",
                "responsibilities": ["Validate claims and approvals"],
                "interfaces": ["REST API"],
                "external_integrations": ["Enterprise SSO"],
            },
            {
                "id": "COMP-002",
                "name": "Relational Database",
                "component_type": "database",
                "responsibilities": ["Persist claims and audit records"],
                "interfaces": ["SQL"],
                "external_integrations": [],
            },
        ],
        "component_interactions": [
            {
                "source_component_id": "COMP-001",
                "target_component_id": "COMP-002",
                "interaction_type": "SQL",
                "data_flow": "Reads and writes expense claims",
            }
        ],
        "external_integrations": ["Enterprise SSO"],
        "database_design": {
            "recommended_technology": "PostgreSQL",
            "justification": "ACID guarantees for approval records.",
            "tables": [
                {
                    "name": "expense_claims",
                    "description": "Submitted travel expense claims.",
                    "columns": [
                        {
                            "name": "id",
                            "data_type": "UUID",
                            "nullable": False,
                            "is_primary_key": True,
                            "is_unique": True,
                            "foreign_key": None,
                            "constraints": ["PRIMARY KEY"],
                        }
                    ],
                    "indexes": [],
                }
            ],
            "relationships": [],
            "index_recommendations": [],
        },
        "api_design": {
            "api_style": "REST",
            "authentication_strategy": "OIDC/SSO Bearer JWT",
            "endpoints": [
                {
                    "name": "Create Expense Claim",
                    "method": "POST",
                    "path": "/api/v1/claims",
                    "description": "Submit a travel expense claim.",
                    "authentication_required": True,
                    "parameters": [],
                    "request_body": {"amount": "number"},
                    "responses": [{"status_code": 201, "description": "Created", "schema_example": {"id": "uuid"}}],
                    "error_responses": [],
                }
            ],
        },
        "technology_stack": [
            {
                "category": "backend",
                "technology": "FastAPI",
                "justification": "Typed REST API framework.",
                "source": "recommended",
            }
        ],
        "diagrams": [
            {
                "diagram_type": "system_architecture",
                "title": "System Architecture",
                "mermaid_code": "flowchart TD\n  COMP001[Expense API] --> COMP002[(PostgreSQL)]",
            },
            {
                "diagram_type": "component_interaction",
                "title": "Component Interaction",
                "mermaid_code": "sequenceDiagram\n  COMP001->>COMP002: Persist Claim",
            },
            {
                "diagram_type": "database_er",
                "title": "Database ER",
                "mermaid_code": "erDiagram\n  expense_claims {\n    uuid id PK\n  }",
            },
        ],
        "technical_decisions": [
            {
                "id": "TD-001",
                "title": "Modular Monolith",
                "decision": "Single FastAPI deployable service.",
                "rationale": "Keeps operational complexity low.",
                "source": "recommended",
            }
        ],
        "technical_constraints": [],
        "security_considerations": ["Enforce JWT auth."],
        "scalability_considerations": [],
        "reliability_considerations": [],
        "architecture_risks": [],
        "assumptions": [],
    }


def _setup_migrated_app(tmp_path: Path, *, use_real_adapters: bool = False):
    db_path = tmp_path / "subphase2.db"
    db_url = f"sqlite:///{db_path.as_posix()}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    settings = Settings(
        _env_file=None,
        ENVIRONMENT="test",
        DEBUG=False,
        LOG_LEVEL="WARNING",
        DATABASE_URL=db_url,
        REGISTER_DEFAULT_MOCK_AGENTS=True,
        USE_REAL_AGENT_ADAPTERS=use_real_adapters,
    )
    return create_app(settings_override=settings)


def _make_forwarding_httpx_client(test_client: TestClient) -> httpx.Client:
    def _handler(request: httpx.Request) -> httpx.Response:
        resp = test_client.request(
            method=request.method,
            url=request.url.path,
            content=request.content,
            headers={"Content-Type": "application/json"},
        )
        return httpx.Response(status_code=resp.status_code, content=resp.content)

    return httpx.Client(transport=httpx.MockTransport(_handler))


def test_register_real_three_agents_preserves_mock_for_agents_4_to_10() -> None:
    registry = AgentAdapterRegistry()
    register_default_mock_agents(registry, step_delay_seconds=0.001)
    for tpl in DEFAULT_SDLC_STAGES[3:]:
        registry.register(
            create_mock_adapter(
                agent_id=f"mock-{tpl.stage_key}",
                slug=tpl.stage_key,
                agent_name=tpl.name,
                role=tpl.role,
            )
        )

    assert len(registry.list_registrations()) == 10
    register_real_three_agents(registry, agent_control_tower_dir=AGENT_TOWER_DIR, replace=True)

    regs = {r.slug: r for r in registry.list_registrations()}
    assert len(regs) == 10
    assert regs["requirement-analysis"].agent_id == "requirement_agent"
    assert regs["project-planning"].agent_id == "planning_agent"
    assert regs["architecture-design"].agent_id == "architecture_agent"
    for slug in ("requirement-analysis", "project-planning", "architecture-design"):
        assert regs[slug].framework == AgentFramework.LANGCHAIN
    for tpl in DEFAULT_SDLC_STAGES[3:]:
        assert regs[tpl.stage_key].framework == AgentFramework.MOCK


async def test_all_three_real_agents_execute_independently_and_report_events_to_backend(
    tmp_path: Path,
) -> None:
    ensure_agent_control_tower_importable(AGENT_TOWER_DIR)
    from agents.common.config import AppConfig

    app = _setup_migrated_app(tmp_path, use_real_adapters=False)
    srs_dict = _sample_srs_dict()
    plan_dict = _sample_plan_dict()
    arch_dict = _sample_architecture_dict()

    try:
        with TestClient(app) as client:
            with _make_forwarding_httpx_client(client) as bridge_httpx:
                cfg = AppConfig(
                    control_tower_base_url="http://127.0.0.1:8000",
                    control_tower_events_path="/api/v1/events",
                    control_tower_events_enabled=True,
                    control_tower_retry_delay_seconds=0.0,
                )
                gateway = AgentIntegrationGateway()

                llm_req = MagicMock()
                llm_req.invoke.return_value = SimpleNamespace(content=json.dumps(srs_dict))
                llm_plan = MagicMock()
                llm_plan.invoke.return_value = SimpleNamespace(content=json.dumps(plan_dict))
                llm_arch = MagicMock()
                llm_arch.invoke.return_value = SimpleNamespace(content=json.dumps(arch_dict))

                for slug, llm_obj in (
                    ("requirement-analysis", llm_req),
                    ("project-planning", llm_plan),
                    ("architecture-design", llm_arch),
                ):
                    adapter = create_real_agent_adapter(
                        slug,
                        agent_control_tower_dir=AGENT_TOWER_DIR,
                        app_config=cfg,
                        llm=llm_obj,
                        httpx_client=bridge_httpx,
                    )
                    assert adapter is not None
                    gateway.register_agent(adapter, replace=True)

                # 1. Requirement Analysis Agent
                res1 = await gateway.start_agent(
                    "requirement-analysis",
                    AgentTaskRequest(
                        task_id="sub2-req-1",
                        workflow_id=None,
                        title="Run Requirement Analysis",
                        input_payload={"project_description": "Employee expense approval portal."},
                    ),
                )
                assert res1.status == AgentRuntimeStatus.COMPLETED
                assert res1.agent_id == "requirement_agent"
                assert res1.framework == AgentFramework.LANGCHAIN
                assert res1.progress == 100
                assert res1.output is not None and "srs" in res1.output
                assert res1.token_usage.total_tokens == 0
                assert res1.cost_type == "unconfigured"
                assert [e.event_type for e in res1.events] == ["task_started", "task_completed"]
                assert all(e.payload["http_status_code"] == 201 for e in res1.events)

                # 2. Project Planning Agent
                res2 = await gateway.start_agent(
                    "project-planning",
                    AgentTaskRequest(
                        task_id="sub2-plan-1",
                        workflow_id=None,
                        title="Run Project Planning",
                        input_payload={"srs": res1.output["srs"], "dependencies": ["requirement_agent"]},
                    ),
                )
                assert res2.status == AgentRuntimeStatus.COMPLETED
                assert res2.agent_id == "planning_agent"
                assert res2.output is not None and "project_plan" in res2.output
                assert [e.event_type for e in res2.events] == ["task_started", "task_completed"]

                # 3. Architecture Design Agent
                res3 = await gateway.start_agent(
                    "architecture-design",
                    AgentTaskRequest(
                        task_id="sub2-arch-1",
                        workflow_id=None,
                        title="Run Architecture Design",
                        input_payload={
                            "srs": res1.output["srs"],
                            "project_plan": res2.output["project_plan"],
                            "dependencies": ["requirement_agent", "planning_agent"],
                        },
                    ),
                )
                assert res3.status == AgentRuntimeStatus.COMPLETED
                assert res3.agent_id == "architecture_agent"
                assert res3.output is not None and "architecture_design" in res3.output
                assert [e.event_type for e in res3.events] == ["task_started", "task_completed"]

                # Events delivered to backend POST /api/v1/events & persisted in DB
                stored = client.get("/api/v1/events?limit=20").json()
                reported_ids = {item["payload"].get("reported_agent_id") for item in stored["items"]}
                assert {"requirement_agent", "planning_agent", "architecture_agent"}.issubset(
                    reported_ids
                )
                assert client.get("/api/v1/monitoring/agents/requirement-analysis").json()["status"] == "completed"
                assert client.get("/api/v1/monitoring/agents/project-planning").json()["status"] == "completed"
                assert client.get("/api/v1/monitoring/agents/architecture-design").json()["status"] == "completed"
    finally:
        clear_database_caches()


async def test_real_agent_adapter_handles_errors_missing_key_and_timeouts(tmp_path: Path) -> None:
    ensure_agent_control_tower_importable(AGENT_TOWER_DIR)
    from agents.common.config import AppConfig

    app = _setup_migrated_app(tmp_path, use_real_adapters=False)
    try:
        with TestClient(app) as client:
            with _make_forwarding_httpx_client(client) as bridge_httpx:
                cfg = AppConfig(
                    control_tower_base_url="http://127.0.0.1:8000",
                    control_tower_events_path="/api/v1/events",
                    control_tower_events_enabled=True,
                    control_tower_retry_delay_seconds=0.0,
                )

                # 1. Missing NVIDIA_API_KEY fails cleanly via ConfigurationError without crashing
                no_key_adapter = create_real_agent_adapter(
                    "requirement-analysis",
                    agent_control_tower_dir=AGENT_TOWER_DIR,
                    app_config=cfg,
                    llm=None,
                    httpx_client=bridge_httpx,
                )
                assert no_key_adapter is not None
                health = await no_key_adapter.health_check()
                assert health.healthy is True
                assert health.details["nvidia_api_key_configured"] is False

                missing_res = await no_key_adapter.start(
                    AgentTaskRequest(
                        task_id="sub2-nokey-1",
                        input_payload={"project_description": "Test project without key"},
                    )
                )
                assert missing_res.status == AgentRuntimeStatus.FAILED
                assert missing_res.error_message is not None and "NVIDIA_API_KEY" in missing_res.error_message
                assert [e.event_type for e in missing_res.events] == ["task_started", "task_failed"]

                # 2. Timeout handling returns FAILED and reports task_failed
                slow_llm = MagicMock()

                def _slow_invoke(_messages):
                    time.sleep(0.25)
                    return SimpleNamespace(content="{}")

                slow_llm.invoke.side_effect = _slow_invoke
                timeout_adapter = create_real_agent_adapter(
                    "requirement-analysis",
                    agent_control_tower_dir=AGENT_TOWER_DIR,
                    app_config=cfg,
                    llm=slow_llm,
                    httpx_client=bridge_httpx,
                    timeout_seconds=0.05,
                )
                assert timeout_adapter is not None
                timeout_res = await timeout_adapter.start(
                    AgentTaskRequest(
                        task_id="sub2-timeout-1",
                        input_payload={"project_description": "Slow project"},
                    )
                )
                assert timeout_res.status == AgentRuntimeStatus.FAILED
                assert "timed out" in (timeout_res.error_message or "").lower()
                assert [e.event_type for e in timeout_res.events] == ["task_started", "task_failed"]
                assert timeout_res.events[-1].payload["http_status_code"] == 201
    finally:
        clear_database_caches()


def test_backend_startup_with_use_real_agent_adapters_registers_hybrid_agents(
    tmp_path: Path,
) -> None:
    app = _setup_migrated_app(tmp_path, use_real_adapters=True)
    try:
        with TestClient(app) as client:
            agents_resp = client.get("/api/v1/agents")
            assert agents_resp.status_code == 200
            items = {a["slug"]: a for a in agents_resp.json()["items"]}
            assert set(items.keys()) == {
                "requirement-analysis",
                "project-planning",
                "architecture-design",
            }
            assert items["requirement-analysis"]["framework"] == "langchain"
            assert items["requirement-analysis"]["config_metadata"]["runtime_agent_id"] == "requirement_agent"
            assert items["project-planning"]["config_metadata"]["runtime_agent_id"] == "planning_agent"
            assert items["architecture-design"]["config_metadata"]["runtime_agent_id"] == "architecture_agent"

            health = client.get("/api/v1/agents/requirement-analysis/health")
            assert health.status_code == 200
            assert health.json()["healthy"] is True
            assert health.json()["framework"] == "langchain"
            assert health.json()["details"]["agent_control_tower_id"] == "requirement_agent"

            # Triggering start with invalid payload records structured failure cleanly
            start_fail = client.post(
                "/api/v1/agents/requirement-analysis/start",
                json={"title": "Invalid payload test", "input_payload": {}},
            )
            assert start_fail.status_code == 200
            assert start_fail.json()["status"] == "failed"
            assert start_fail.json()["error_message"] is not None
    finally:
        clear_database_caches()
