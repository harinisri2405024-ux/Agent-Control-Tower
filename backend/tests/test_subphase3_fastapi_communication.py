"""Subphase 3 tests verifying FastAPI agent execution, monitoring, workflows, and security."""

from __future__ import annotations

import json
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.database import clear_database_caches, session_scope
from app.core.security import create_access_token, hash_password
from app.integrations.agents import REAL_AGENT_SLUGS
from app.integrations.agents.nemotron_adapter import ensure_agent_control_tower_importable
from app.main import create_app
from app.models import User

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
AGENT_TOWER_DIR = ROOT_DIR / "Agent-Control-Tower"


def _sample_srs() -> dict[str, object]:
    return {
        "project_summary": "Internal travel expense approval web portal.",
        "project_objectives": ["Allow employees to submit travel expense claims"],
        "stakeholders_and_roles": [
            {"role": "Employee", "description": "Submits claims with receipts."}
        ],
        "functional_requirements": [
            {
                "id": "FR-001",
                "title": "Submit Expense Claim",
                "description": "Employees submit expense claims with amount and category.",
                "priority": "high",
                "source": "client_provided",
            }
        ],
        "non_functional_requirements": [
            {
                "id": "NFR-001",
                "category": "security",
                "description": "Enforce JWT RBAC on approval endpoints.",
                "metric": "100% authenticated endpoints",
            }
        ],
        "system_constraints": ["Web portal delivery."],
        "assumptions": ["SSO enabled."],
        "project_risks": [
            {
                "id": "RSK-001",
                "description": "Large receipt uploads could slow claims.",
                "impact": "medium",
                "mitigation": "Validate file size.",
            }
        ],
        "acceptance_criteria": [
            {
                "id": "AC-001",
                "requirement_id": "FR-001",
                "criterion": "Claim persists with pending status.",
            }
        ],
        "missing_or_unclear_requirements": [],
        "clarification_questions": [],
        "clarification_needed": False,
    }


def _sample_plan() -> dict[str, object]:
    return {
        "project_summary": "Delivery plan for the Expense Approval Portal.",
        "milestones_overview": "Deliver core claim submission and approval in Sprint 1.",
        "tasks": [
            {
                "id": "TASK-001",
                "title": "Implement Expense Claim API",
                "description": "Create endpoints and schema validation.",
                "priority": "high",
                "subtasks": [{"id": "SUB-001", "title": "Claim POST route", "description": "Create API"}],
                "estimated_duration": "3 days (estimated)",
                "estimated_effort_hours": 24.0,
                "requirement_ids": ["FR-001", "NFR-001"],
            }
        ],
        "phases_or_sprints": [
            {
                "id": "SPRINT-1",
                "name": "Sprint 1",
                "goal": "Core expense claim API",
                "task_ids": ["TASK-001"],
                "estimated_duration": "1 week (estimated)",
            }
        ],
        "dependencies": [],
        "milestones": [
            {
                "id": "MS-001",
                "name": "MVP Ready",
                "description": "Claim intake operational.",
                "task_ids": ["TASK-001"],
                "expected_completion_point": "End of Week 1 (estimate)",
            }
        ],
        "resource_suggestions": [
            {
                "role": "Backend Engineer",
                "required_skills": ["Python", "FastAPI"],
                "suggested_allocation": "1 FTE",
                "assigned_task_ids": ["TASK-001"],
            }
        ],
        "estimated_timeline": {
            "total_estimated_duration": "1 week (estimated)",
            "is_estimate": True,
            "estimation_assumptions": ["Single sprint delivery."],
        },
        "planning_risks": [],
        "assumptions": [],
    }


def _sample_architecture() -> dict[str, object]:
    return {
        "project_summary": "Modular FastAPI + PostgreSQL expense portal.",
        "architecture_style": "Modular Monolith with REST API",
        "system_architecture": "Frontend connects over HTTPS to FastAPI backed by PostgreSQL.",
        "components": [
            {
                "id": "COMP-001",
                "name": "Expense API",
                "component_type": "backend",
                "responsibilities": ["Handle expense claims"],
                "interfaces": ["REST API"],
                "external_integrations": [],
            },
            {
                "id": "COMP-002",
                "name": "PostgreSQL DB",
                "component_type": "database",
                "responsibilities": ["Persist expense records"],
                "interfaces": ["SQL"],
                "external_integrations": [],
            },
        ],
        "component_interactions": [
            {
                "source_component_id": "COMP-001",
                "target_component_id": "COMP-002",
                "interaction_type": "SQL",
                "data_flow": "Read/write expense claims",
            }
        ],
        "external_integrations": [],
        "database_design": {
            "recommended_technology": "PostgreSQL",
            "justification": "Transactional consistency for financial claims.",
            "tables": [
                {
                    "name": "expense_claims",
                    "description": "Submitted claims",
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
            "authentication_strategy": "Bearer JWT",
            "endpoints": [
                {
                    "name": "Create Claim",
                    "method": "POST",
                    "path": "/api/v1/claims",
                    "description": "Submit expense claim.",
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
                "justification": "Async Python REST framework.",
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
                "decision": "Deploy single FastAPI backend.",
                "rationale": "Simple operational footprint.",
                "source": "recommended",
            }
        ],
        "technical_constraints": [],
        "security_considerations": ["Require JWT auth."],
        "scalability_considerations": [],
        "reliability_considerations": [],
        "architecture_risks": [],
        "assumptions": [],
    }


def _setup_app(
    tmp_path: Path,
    *,
    use_real_adapters: bool = True,
    agent_api_key: str | None = None,
    jwt_secret: str | None = None,
    task_timeout_seconds: int = 300,
):
    db_path = tmp_path / "subphase3.db"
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
        LOG_FORMAT="json",
        DATABASE_URL=db_url,
        REGISTER_DEFAULT_MOCK_AGENTS=True,
        USE_REAL_AGENT_ADAPTERS=use_real_adapters,
        AGENT_CONTROL_TOWER_DIR=str(AGENT_TOWER_DIR),
        TASK_TIMEOUT_SECONDS=task_timeout_seconds,
        AGENT_API_KEY=agent_api_key,
        JWT_SECRET_KEY=jwt_secret,
    )
    return create_app(settings_override=settings), db_url


def _wire_mock_llms_on_real_adapters(app, *, fail_planning: bool = False) -> None:
    """Attach mock LLM clients onto the already-registered real LangChain adapters."""
    ensure_agent_control_tower_importable(AGENT_TOWER_DIR)
    from agents.common.config import AppConfig

    cfg = AppConfig(
        control_tower_events_enabled=False,
        control_tower_retry_delay_seconds=0.0,
    )

    llm_req = MagicMock()
    llm_req.invoke.return_value = SimpleNamespace(content=json.dumps(_sample_srs()))

    llm_plan = MagicMock()
    if fail_planning:
        llm_plan.invoke.side_effect = RuntimeError("Simulated upstream LLM outage")
    else:
        llm_plan.invoke.return_value = SimpleNamespace(content=json.dumps(_sample_plan()))

    llm_arch = MagicMock()
    llm_arch.invoke.return_value = SimpleNamespace(content=json.dumps(_sample_architecture()))

    llm_map = {
        "requirement-analysis": llm_req,
        "project-planning": llm_plan,
        "architecture-design": llm_arch,
    }
    for slug in REAL_AGENT_SLUGS:
        adapter = app.state.agent_gateway.registry.get(slug)
        adapter._explicit_app_config = cfg
        adapter._explicit_llm = llm_map[slug]


def test_fastapi_start_all_three_real_agents_events_monitoring_and_mock_4_to_10(
    tmp_path: Path,
) -> None:
    app, _ = _setup_app(tmp_path, use_real_adapters=True)
    _wire_mock_llms_on_real_adapters(app)

    try:
        with TestClient(app) as client:
            # Verify Agents 1-3 synced with framework='langchain'
            agents_list = client.get("/api/v1/agents?limit=50")
            assert agents_list.status_code == 200
            by_slug = {item["slug"]: item for item in agents_list.json()["items"]}
            assert by_slug["requirement-analysis"]["framework"] == "langchain"
            assert by_slug["project-planning"]["framework"] == "langchain"
            assert by_slug["architecture-design"]["framework"] == "langchain"

            # 1. Start Requirement Analysis Agent via FastAPI
            r1 = client.post(
                "/api/v1/agents/requirement-analysis/start",
                json={
                    "title": "Analyze Portal SRS",
                    "input_payload": {"project_description": "Employee travel expense approval portal."},
                },
            )
            assert r1.status_code == 200
            b1 = r1.json()
            assert b1["status"] == "completed"
            assert b1["framework"] == "langchain"
            assert b1["agent_id"] == "requirement_agent"
            assert b1["progress"] == 100
            assert "srs" in b1["output"]
            assert [e["event_type"] for e in b1["events"]] == ["task_started", "task_completed"]
            assert b1["events"][0]["payload"]["reported_agent_id"] == "requirement_agent"
            assert b1["events"][0]["payload"]["delivery_mode"] == "in_process"

            # 2. Start Project Planning Agent via FastAPI using output from Agent 1
            r2 = client.post(
                "/api/v1/agents/project-planning/start",
                json={
                    "title": "Build Project Plan",
                    "input_payload": {
                        "srs": b1["output"]["srs"],
                        "dependencies": ["requirement_agent"],
                    },
                },
            )
            assert r2.status_code == 200
            b2 = r2.json()
            assert b2["status"] == "completed"
            assert b2["agent_id"] == "planning_agent"
            assert "project_plan" in b2["output"]
            assert [e["event_type"] for e in b2["events"]] == ["task_started", "task_completed"]

            # 3. Start Architecture Design Agent via FastAPI using outputs from Agents 1 & 2
            r3 = client.post(
                "/api/v1/agents/architecture-design/start",
                json={
                    "title": "Design System Architecture",
                    "input_payload": {
                        "srs": b1["output"]["srs"],
                        "project_plan": b2["output"]["project_plan"],
                        "dependencies": ["requirement_agent", "planning_agent"],
                    },
                },
            )
            assert r3.status_code == 200
            b3 = r3.json()
            assert b3["status"] == "completed"
            assert b3["agent_id"] == "architecture_agent"
            assert "architecture_design" in b3["output"]
            assert [e["event_type"] for e in b3["events"]] == ["task_started", "task_completed"]

            # Verify persisted monitoring, events (exactly 2 per agent, zero duplicates), logs & execution history
            for slug, expected_runtime_id in (
                ("requirement-analysis", "requirement_agent"),
                ("project-planning", "planning_agent"),
                ("architecture-design", "architecture_agent"),
            ):
                status_resp = client.get(f"/api/v1/agents/{slug}/status")
                assert status_resp.status_code == 200
                assert status_resp.json()["status"] == "completed"
                assert status_resp.json()["runtime_attached"] is True

                hist_resp = client.get(f"/api/v1/agents/{slug}/executions")
                assert hist_resp.status_code == 200
                assert hist_resp.json()["total"] == 1
                assert hist_resp.json()["items"][0]["status"] == "completed"

                mon_resp = client.get(f"/api/v1/monitoring/agents/{slug}")
                assert mon_resp.status_code == 200
                snap = mon_resp.json()
                assert snap["online_status"] == "online"
                assert snap["status"] == "completed"
                assert snap["total_executions"] == 1
                assert snap["successful_executions"] == 1
                assert snap["failed_executions"] == 0
                assert snap["last_heartbeat_at"] is not None

                agent_uuid = snap["agent_id"]
                ev_resp = client.get(f"/api/v1/events?agent_id={agent_uuid}")
                assert ev_resp.status_code == 200
                ev_items = ev_resp.json()["items"]
                assert len(ev_items) == 2
                assert {item["event_type"] for item in ev_items} == {"task_started", "task_completed"}
                assert all(
                    item["payload"]["reported_agent_id"] == expected_runtime_id
                    for item in ev_items
                )

                log_resp = client.get(f"/api/v1/logs?agent_id={agent_uuid}")
                assert log_resp.status_code == 200
                assert log_resp.json()["total"] >= 2

            # Preserve Mock execution behavior for Agents 4-10
            coding_reg = client.post(
                "/api/v1/agents",
                json={
                    "slug": "coding",
                    "name": "Coding Agent",
                    "framework": "mock",
                    "role": "coding",
                },
            )
            assert coding_reg.status_code == 201
            mock_run = client.post(
                "/api/v1/agents/coding/start",
                json={"title": "Implement Expense Routes", "input_payload": {"files": 4}},
            )
            assert mock_run.status_code == 200
            mock_body = mock_run.json()
            assert mock_body["status"] == "completed"
            assert mock_body["framework"] == "mock"
            assert mock_body["token_usage"]["total_tokens"] > 0
    finally:
        clear_database_caches()


def test_fastapi_error_timeout_failure_persistence_and_security_preservation(
    tmp_path: Path,
) -> None:
    jwt_secret = "subphase3-jwt-test-secret-with-safe-length-32chars"
    app, db_url = _setup_app(
        tmp_path,
        use_real_adapters=True,
        agent_api_key="subphase3-secret-key",
        jwt_secret=jwt_secret,
    )

    try:
        with TestClient(app) as client:
            # Prepare admin/operator and viewer JWT tokens to confirm RBAC remains intact
            with session_scope(db_url) as db:
                op_user = User(
                    email="op3@nexus.local",
                    username="operator_sp3",
                    full_name="Operator SP3",
                    hashed_password=hash_password("OperatorPass123!"),
                    role="operator",
                    is_active=True,
                )
                viewer_user = User(
                    email="view3@nexus.local",
                    username="viewer_sp3",
                    full_name="Viewer SP3",
                    hashed_password=hash_password("ViewerPass123!"),
                    role="viewer",
                    is_active=True,
                )
                db.add_all([op_user, viewer_user])
                db.flush()
                op_id, op_name, op_role = str(op_user.id), op_user.username, op_user.role
                vw_id, vw_name, vw_role = str(viewer_user.id), viewer_user.username, viewer_user.role

            settings = app.state.settings
            op_token, _ = create_access_token(subject=op_id, role=op_role, username=op_name, settings=settings)
            vw_token, _ = create_access_token(subject=vw_id, role=vw_role, username=vw_name, settings=settings)

            # 1. Missing NVIDIA_API_KEY configuration failure through FastAPI execution + WebSocket alert
            ensure_agent_control_tower_importable(AGENT_TOWER_DIR)
            from agents.common.config import AppConfig

            req_adapter = app.state.agent_gateway.registry.get("requirement-analysis")
            req_adapter._explicit_app_config = AppConfig(
                nvidia_api_key=None,
                control_tower_events_enabled=False,
                control_tower_retry_delay_seconds=0.0,
            )
            req_adapter._explicit_llm = None

            with client.websocket_connect("/api/v1/ws/dashboard") as ws_dash:
                fail_resp = client.post(
                    "/api/v1/agents/requirement-analysis/start",
                    json={
                        "title": "Run Without API Key",
                        "input_payload": {"project_description": "Should fail cleanly without NVIDIA_API_KEY"},
                    },
                )
                assert fail_resp.status_code == 200
                fail_body = fail_resp.json()
                assert fail_body["status"] == "failed"
                assert "NVIDIA_API_KEY" in (fail_body["error_message"] or "")
                assert [e["event_type"] for e in fail_body["events"]] == ["task_started", "task_failed"]

                ws_events = []
                for _ in range(10):
                    msg = ws_dash.receive_json()
                    ws_events.append(msg["event_type"])
                    if msg["event_type"] == "failure.alert":
                        break
                assert "agent.status_changed" in ws_events
                assert "failure.alert" in ws_events

            # Verify agent status, FailureRecord, and ERROR log persisted
            assert client.get("/api/v1/agents/requirement-analysis/status").json()["status"] == "failed"
            failures = client.get("/api/v1/failures").json()
            assert failures["total"] >= 1
            assert any("NVIDIA_API_KEY" in f["error_message"] for f in failures["items"])

            # 2. Timeout failure on real adapter via FastAPI
            slow_llm = MagicMock()

            def _slow_invoke(_messages):
                time.sleep(0.25)
                return SimpleNamespace(content="{}")

            slow_llm.invoke.side_effect = _slow_invoke
            req_adapter._explicit_llm = slow_llm
            req_adapter._timeout_seconds = 0.05

            timeout_resp = client.post(
                "/api/v1/agents/requirement-analysis/start",
                json={
                    "title": "Run Timeout Test",
                    "input_payload": {"project_description": "Trigger execution timeout."},
                },
            )
            assert timeout_resp.status_code == 200
            timeout_body = timeout_resp.json()
            assert timeout_body["status"] == "failed"
            assert "timed out" in (timeout_body["error_message"] or "").lower()
            assert [e["event_type"] for e in timeout_body["events"]] == ["task_started", "task_failed"]

            # 3. Standardized FastAPI ErrorResponse checks (404, 422, 409)
            assert client.post("/api/v1/agents/unknown-agent/start", json={}).status_code == 404
            bad_req = client.post(
                "/api/v1/agents/requirement-analysis/start",
                json={"title": ""},
            )
            assert bad_req.status_code == 422
            assert bad_req.json()["error"]["code"] == "REQUEST_VALIDATION_ERROR"

            # 4. API key preservation on POST /api/v1/events
            event_payload = {
                "agent_id": "requirement_agent",
                "task_id": "sp3-ev-1",
                "workflow_id": None,
                "status": "started",
                "timestamp": "2026-12-12T15:00:00Z",
                "event_type": "task_started",
                "message": "External agent started",
                "error": None,
                "dependencies": [],
            }
            assert client.post("/api/v1/events", json=event_payload).status_code == 401
            assert (
                client.post(
                    "/api/v1/events",
                    json=event_payload,
                    headers={"X-API-Key": "subphase3-secret-key"},
                ).status_code
                == 201
            )
            invalid_event = dict(event_payload, event_type="unsupported_event_xyz")
            assert (
                client.post(
                    "/api/v1/events",
                    json=invalid_event,
                    headers={"X-API-Key": "subphase3-secret-key"},
                ).status_code
                == 422
            )

            # 5. JWT & RBAC preservation on human control routes + deactivated 409 check
            assert (
                client.post(
                    "/api/v1/control/agents/requirement-analysis/pause",
                    json={"reason": "Unauthenticated check"},
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/api/v1/control/agents/requirement-analysis/pause",
                    json={"reason": "Viewer forbidden check"},
                    headers={"Authorization": f"Bearer {vw_token}"},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/control/agents/requirement-analysis/pause",
                    json={"reason": "Operator pause check"},
                    headers={"Authorization": f"Bearer {op_token}"},
                ).status_code
                == 200
            )

            # Deactivated agent cannot execute (409)
            assert client.delete("/api/v1/agents/requirement-analysis").status_code == 200
            assert (
                client.post(
                    "/api/v1/agents/requirement-analysis/start",
                    json={"title": "After deactivation"},
                ).status_code
                == 409
            )
    finally:
        clear_database_caches()


def test_hybrid_10_stage_workflow_chaining_dependencies_and_failure_blocking(
    tmp_path: Path,
) -> None:
    app, _ = _setup_app(tmp_path, use_real_adapters=True)
    _wire_mock_llms_on_real_adapters(app, fail_planning=False)

    try:
        with TestClient(app) as client:
            # 1. Create a 10-stage workflow (Stages 1-3 real LangChain, Stages 4-10 auto-provisioned Mock)
            create_wf = client.post(
                "/api/v1/workflows",
                json={
                    "project_key": "portal",
                    "project_name": "Expense Approval Portal",
                    "name": "Hybrid Subphase 3 Pipeline",
                },
            )
            assert create_wf.status_code == 201
            wf = create_wf.json()
            wf_id = wf["id"]
            assert len(wf["stages"]) == 10

            # Prerequisite dependency guard: cannot run Project Planning before Requirement Analysis completes
            premature = client.post(
                f"/api/v1/workflows/{wf_id}/stages/project-planning/run",
                json={},
            )
            assert premature.status_code == 409
            assert "prerequisite" in premature.json()["error"]["message"].lower()

            # 2. Start workflow with only initial project_description -> Stages 1->2->3 chain outputs & Stages 4-10 mock complete
            run_resp = client.post(
                f"/api/v1/workflows/{wf_id}/start",
                json={
                    "max_concurrency": 4,
                    "input_payload": {
                        "project_description": "Build an enterprise expense approval portal.",
                    },
                },
            )
            assert run_resp.status_code == 200
            run_body = run_resp.json()
            assert run_body["workflow"]["status"] == "completed"
            assert run_body["workflow"]["progress_percent"] == 100
            assert run_body["failed_stages"] == []
            assert run_body["blocked_stages"] == []

            stages_by_key = {s["stage_key"]: s for s in run_body["workflow"]["stages"]}
            assert all(st["status"] == "completed" for st in stages_by_key.values())

            # Verify chained outputs persisted per task & dependencies recorded
            tasks_resp = client.get(f"/api/v1/workflows/{wf_id}/tasks?limit=20")
            assert tasks_resp.status_code == 200
            tasks_items = tasks_resp.json()["items"]
            assert len(tasks_items) == 10

            stage_id_to_key = {s["id"]: s["stage_key"] for s in run_body["workflow"]["stages"]}
            outputs_by_stage = {
                stage_id_to_key[t["stage_id"]]: t["output_payload"]
                for t in tasks_items
            }
            inputs_by_stage = {
                stage_id_to_key[t["stage_id"]]: t["input_payload"]
                for t in tasks_items
            }
            assert "srs" in outputs_by_stage["requirement-analysis"]
            assert "project_plan" in outputs_by_stage["project-planning"]
            assert "architecture_design" in outputs_by_stage["architecture-design"]
            assert inputs_by_stage["project-planning"]["dependencies"] == ["requirement_agent"]
            assert inputs_by_stage["architecture-design"]["dependencies"] == ["planning_agent"]
            assert "summary" in outputs_by_stage["coding"]  # MockAgent Stage 5

            execs_resp = client.get(f"/api/v1/workflows/{wf_id}/executions")
            assert execs_resp.status_code == 200
            assert execs_resp.json()["total"] == 10

            dep_graph = client.get(f"/api/v1/workflows/{wf_id}/dependency-graph")
            assert dep_graph.status_code == 200
            assert len(dep_graph.json()["execution_layers"]) >= 5

            # 3. Failure in Stage 2 (real Project Planning Agent fails) blocks downstream Stages 3..10 & logs impact
            _wire_mock_llms_on_real_adapters(app, fail_planning=True)
            wf2 = client.post(
                "/api/v1/workflows",
                json={
                    "project_key": "portal-fail",
                    "project_name": "Failing Hybrid Pipeline",
                    "name": "Failure Propagation Run",
                },
            ).json()
            wf2_id = wf2["id"]

            fail_wf_run = client.post(
                f"/api/v1/workflows/{wf2_id}/start",
                json={
                    "max_concurrency": 4,
                    "input_payload": {"project_description": "Test Stage 2 failure propagation."},
                },
            )
            assert fail_wf_run.status_code == 200
            fail_wf_body = fail_wf_run.json()
            assert fail_wf_body["workflow"]["status"] == "failed"
            assert fail_wf_body["failed_stages"] == ["project-planning"]
            assert set(fail_wf_body["blocked_stages"]) == {
                "architecture-design",
                "ui-ux-design",
                "coding",
                "code-review",
                "testing",
                "security",
                "deployment",
                "monitoring",
            }
            fail_stages = {s["stage_key"]: s for s in fail_wf_body["workflow"]["stages"]}
            assert fail_stages["requirement-analysis"]["status"] == "completed"
            assert fail_stages["project-planning"]["status"] == "failed"
            assert fail_stages["architecture-design"]["status"] == "blocked"

            # Verify FailureRecord & DAG impact analysis API
            wf2_failures = client.get(f"/api/v1/failures?workflow_id={wf2_id}").json()
            assert wf2_failures["total"] == 1
            failure_id = wf2_failures["items"][0]["id"]
            impact_resp = client.get(f"/api/v1/failures/{failure_id}/impact")
            assert impact_resp.status_code == 200
            impact = impact_resp.json()
            assert impact["failed_stage_key"] == "project-planning"
            assert "architecture-design" in impact["direct_impacted_stages"]
            assert "monitoring" in impact["indirect_impacted_stages"]
    finally:
        clear_database_caches()
