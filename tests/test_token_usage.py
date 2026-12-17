"""Unit and mocked integration tests for NVIDIA Nemotron token usage reporting."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
from langchain_core.messages import AIMessage

from agents.architecture_agent import ArchitectureDesignAgent
from agents.common.base_agent import AgentInput, BaseAgent
from agents.common.config import AppConfig, load_config
from agents.common.event_reporter import EventReporter, TokenUsageEvent
from agents.common.llm import clear_shared_llm_cache, extract_token_usage
from agents.planning_agent import ProjectPlanningAgent
from agents.planning_agent.schemas import ProjectPlan
from agents.requirement_agent import RequirementAnalysisAgent
from agents.requirement_agent.schemas import SoftwareRequirementsSpecification

EXPECTED_EVENT_FIELDS = {
    "agent_id",
    "task_id",
    "workflow_id",
    "status",
    "timestamp",
    "event_type",
    "message",
    "error",
    "dependencies",
}

EXPECTED_USAGE_FIELDS = {
    "usage_id",
    "agent_id",
    "task_id",
    "workflow_id",
    "model_name",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "timestamp",
}


class DummyTrackedAgent(BaseAgent):
    """Minimal agent calling invoke_model to verify BaseAgent usage tracking."""

    def execute(self, agent_input: AgentInput) -> dict[str, object]:
        response = self.invoke_model(
            [{"role": "user", "content": agent_input.payload.get("prompt", "hi")}],
            agent_input=agent_input,
        )
        return {"reply": getattr(response, "content", "")}


def _sample_srs() -> SoftwareRequirementsSpecification:
    return SoftwareRequirementsSpecification(
        project_summary="Expense approval portal for employees and managers.",
        project_objectives=["Submit claims", "Approve within 48 hours"],
        functional_requirements=[
            {
                "id": "FR-001",
                "title": "Submit Claim",
                "description": "Employees submit claims with receipts.",
                "priority": "high",
            }
        ],
        non_functional_requirements=[
            {
                "id": "NFR-001",
                "category": "Security",
                "description": "Require authentication.",
                "metric": "100% authenticated endpoints",
            }
        ],
    )


def _sample_plan() -> ProjectPlan:
    return ProjectPlan(
        project_summary="Delivery plan for Expense Portal.",
        tasks=[
            {
                "id": "TASK-001",
                "title": "Auth & Claims",
                "description": "Implement authentication and claim submission.",
                "priority": "high",
                "estimated_duration": "3 days (estimated)",
                "requirement_ids": ["FR-001", "NFR-001"],
            }
        ],
        estimated_timeline={
            "total_estimated_duration": "3 days (estimated)",
            "is_estimate": True,
        },
    )


def _sample_srs_json() -> str:
    return json.dumps(
        {
            "project_summary": "Expense approval portal.",
            "project_objectives": ["Digitize travel claims."],
            "stakeholders_and_roles": [
                {"role": "Employee", "description": "Submits claims."}
            ],
            "functional_requirements": [
                {
                    "id": "FR-001",
                    "title": "Submit Claim",
                    "description": "Employees submit expense claims.",
                    "priority": "high",
                    "source": "client_provided",
                }
            ],
            "non_functional_requirements": [
                {
                    "id": "NFR-001",
                    "category": "Security",
                    "description": "Authenticated access only.",
                    "metric": "100%",
                }
            ],
            "system_constraints": ["Web portal"],
            "assumptions": ["SSO available"],
            "project_risks": [],
            "acceptance_criteria": [],
            "missing_or_unclear_requirements": [],
            "clarification_questions": [],
            "clarification_needed": False,
        }
    )


def _sample_plan_json() -> str:
    return json.dumps(_sample_plan().model_dump(mode="json"))


def _sample_architecture_json() -> str:
    return json.dumps(
        {
            "project_summary": "Layered web architecture.",
            "architecture_style": "Modular Monolith",
            "system_architecture": "Web portal with REST API and PostgreSQL.",
            "components": [
                {
                    "id": "COMP-001",
                    "name": "API Service",
                    "component_type": "backend",
                    "responsibilities": ["Handle expense claims"],
                }
            ],
            "component_interactions": [],
            "database_design": {
                "recommended_technology": "PostgreSQL",
                "tables": [
                    {
                        "name": "claims",
                        "columns": [
                            {"name": "id", "data_type": "UUID", "is_primary_key": True}
                        ],
                    }
                ],
                "relationships": [],
            },
            "api_design": {
                "api_style": "REST",
                "authentication_strategy": "SSO JWT",
                "endpoints": [
                    {
                        "name": "Create Claim",
                        "method": "POST",
                        "path": "/api/v1/claims",
                        "description": "Create claim",
                        "responses": [{"status_code": 201, "description": "Created"}],
                    }
                ],
            },
            "technology_stack": [
                {
                    "category": "backend",
                    "technology": "FastAPI",
                    "justification": "Typed REST API",
                }
            ],
            "diagrams": [
                {
                    "diagram_type": "system_architecture",
                    "title": "System",
                    "mermaid_code": "flowchart TD\n  A[UI] --> B[API]",
                },
                {
                    "diagram_type": "component_interaction",
                    "title": "Interactions",
                    "mermaid_code": "sequenceDiagram\n  UI->>API: POST",
                },
                {
                    "diagram_type": "database_er",
                    "title": "ER",
                    "mermaid_code": "erDiagram\n  claims { UUID id PK }",
                },
            ],
            "technical_decisions": [],
            "security_considerations": ["Require auth"],
            "scalability_considerations": ["Stateless API"],
            "architecture_risks": [],
            "assumptions": [],
        }
    )


class TestTokenUsageExtraction(unittest.TestCase):
    """Tests for extracting token counts from NVIDIA Nemotron responses."""

    def test_extracts_from_usage_metadata_and_model_name(self) -> None:
        msg = AIMessage(
            content="hello",
            usage_metadata={
                "input_tokens": 120,
                "output_tokens": 240,
                "total_tokens": 360,
            },
            response_metadata={"model_name": "nvidia/nemotron-3.5-bolt-e4b"},
        )
        usage = extract_token_usage(msg, default_model="fallback-model")
        self.assertIsNotNone(usage)
        assert usage is not None
        self.assertEqual(usage.input_tokens, 120)
        self.assertEqual(usage.output_tokens, 240)
        self.assertEqual(usage.total_tokens, 360)
        self.assertEqual(usage.model_name, "nvidia/nemotron-3.5-bolt-e4b")

    def test_extracts_from_response_metadata_token_usage_fallback(self) -> None:
        msg = AIMessage(
            content="hello",
            response_metadata={
                "token_usage": {
                    "prompt_tokens": 80,
                    "completion_tokens": 45,
                    "total_tokens": 125,
                },
            },
        )
        usage = extract_token_usage(msg, default_model="nvidia/nemotron-3.5-bolt-e4b")
        self.assertIsNotNone(usage)
        assert usage is not None
        self.assertEqual(usage.input_tokens, 80)
        self.assertEqual(usage.output_tokens, 45)
        self.assertEqual(usage.total_tokens, 125)
        self.assertEqual(usage.model_name, "nvidia/nemotron-3.5-bolt-e4b")

    def test_missing_or_mock_usage_returns_none_without_fabrication(self) -> None:
        self.assertIsNone(extract_token_usage(AIMessage(content="no usage")))
        self.assertIsNone(extract_token_usage(MagicMock(content="mocked")))
        self.assertIsNone(
            extract_token_usage(
                AIMessage(content="bad", response_metadata={"token_usage": "bad"})
            )
        )

    def test_invalid_usage_metadata_falls_back_to_token_usage(self) -> None:
        msg = MagicMock(
            content="ok",
            usage_metadata={"input_tokens": None, "output_tokens": 50},
            response_metadata={
                "model_name": "nvidia/nemotron-3.5-bolt-e4b",
                "token_usage": {
                    "prompt_tokens": 60,
                    "completion_tokens": 40,
                    "total_tokens": 100,
                },
            },
        )
        usage = extract_token_usage(msg)
        self.assertIsNotNone(usage)
        assert usage is not None
        self.assertEqual(usage.input_tokens, 60)
        self.assertEqual(usage.output_tokens, 40)
        self.assertEqual(usage.total_tokens, 100)

    def test_partial_token_metadata_returns_none_and_omitted_total_derives_sum(
        self,
    ) -> None:
        # Missing output_tokens must return None rather than fabricating 0.
        missing_output = MagicMock(
            content="partial",
            usage_metadata={"input_tokens": 100, "total_tokens": 100},
            response_metadata={},
        )
        self.assertIsNone(extract_token_usage(missing_output))

        # Only total_tokens without input/output must return None.
        only_total = MagicMock(
            content="partial",
            usage_metadata=None,
            response_metadata={"token_usage": {"total_tokens": 250}},
        )
        self.assertIsNone(extract_token_usage(only_total))

        # Valid input & output with omitted total_tokens derives input + output.
        omitted_total = MagicMock(
            content="ok",
            usage_metadata=None,
            response_metadata={
                "token_usage": {"prompt_tokens": 90, "completion_tokens": 110}
            },
        )
        usage = extract_token_usage(omitted_total, default_model="nvidia/nemotron-3.5-bolt-e4b")
        self.assertIsNotNone(usage)
        assert usage is not None
        self.assertEqual(usage.input_tokens, 90)
        self.assertEqual(usage.output_tokens, 110)
        self.assertEqual(usage.total_tokens, 200)


class TestTokenUsageConfigAndReporter(unittest.TestCase):
    """Tests for usage configuration, endpoint delivery, auth, and retry idempotency."""

    def test_usage_config_defaults_and_dotenv_loading(self) -> None:
        default_cfg = AppConfig(control_tower_events_enabled=False)
        self.assertEqual(default_cfg.usage_url, "http://localhost:8000/api/v1/usage")
        self.assertFalse(default_cfg.effective_usage_enabled)

        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text(
                "\n".join(
                    [
                        "CONTROL_TOWER_BASE_URL=http://127.0.0.1:8000",
                        "CONTROL_TOWER_USAGE_PATH=/api/v1/usage",
                        "CONTROL_TOWER_USAGE_ENABLED=true",
                        "CONTROL_TOWER_API_KEY=ct-secret-key",
                        "CONTROL_TOWER_AUTH_HEADER=X-API-Key",
                    ]
                ),
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                cfg = load_config(dotenv_path=env_file, override=True)

        self.assertEqual(cfg.usage_url, "http://127.0.0.1:8000/api/v1/usage")
        self.assertTrue(cfg.effective_usage_enabled)
        self.assertEqual(
            cfg.build_control_tower_auth_headers(),
            {"X-API-Key": "ct-secret-key"},
        )

    def test_event_reporter_preserves_positional_init_compatibility(self) -> None:
        cfg = AppConfig()
        reporter = EventReporter(
            cfg,
            "http://custom.local/events",
            7.5,
            False,
            2,
            0.25,
        )
        self.assertEqual(reporter.endpoint_url, "http://custom.local/events")
        self.assertEqual(reporter.timeout_seconds, 7.5)
        self.assertFalse(reporter.enabled)
        self.assertEqual(reporter.max_retries, 2)
        self.assertEqual(reporter.retry_delay_seconds, 0.25)

    def test_disabled_usage_reporting_makes_zero_http_requests(self) -> None:
        calls = 0

        def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(200)

        config = AppConfig(control_tower_usage_enabled=False)
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            event = reporter.build_usage_event(
                agent_id="requirement_agent",
                task_id="t-disabled",
                model_name="nvidia/nemotron-3.5-bolt-e4b",
                input_tokens=10,
                output_tokens=20,
                total_tokens=30,
            )
            result = reporter.report_token_usage(event)

        self.assertFalse(result.delivered)
        self.assertEqual(result.attempts, 0)
        self.assertIsNone(result.status_code)
        self.assertEqual(calls, 0)

    def test_reports_usage_with_x_api_key_and_reuses_usage_id_on_retries(self) -> None:
        sent_requests: list[tuple[str, dict[str, str], dict[str, object]]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent_requests.append(
                (
                    str(request.url),
                    dict(request.headers),
                    json.loads(request.content.decode("utf-8")),
                )
            )
            if len(sent_requests) < 3:
                return httpx.Response(503)
            return httpx.Response(201, json={"status": "recorded"})

        config = AppConfig(
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_usage_path="/api/v1/usage",
            control_tower_api_key="test-api-key",
            control_tower_auth_header="X-API-Key",
            control_tower_max_retries=3,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            usage_event = reporter.build_usage_event(
                agent_id="requirement_agent",
                task_id="ext-task-101",
                workflow_id="ext-wf-101",
                model_name="nvidia/nemotron-3.5-bolt-e4b",
                input_tokens=100,
                output_tokens=200,
                total_tokens=300,
            )
            result = reporter.report_token_usage(usage_event)

        self.assertTrue(result.delivered)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(len(sent_requests), 3)

        seen_usage_ids = set()
        for url, headers, body in sent_requests:
            self.assertEqual(url, "http://127.0.0.1:8000/api/v1/usage")
            self.assertEqual(headers.get("x-api-key"), "test-api-key")
            self.assertEqual(set(body.keys()), EXPECTED_USAGE_FIELDS)
            self.assertEqual(body["agent_id"], "requirement_agent")
            self.assertEqual(body["task_id"], "ext-task-101")
            self.assertEqual(body["workflow_id"], "ext-wf-101")
            self.assertEqual(body["model_name"], "nvidia/nemotron-3.5-bolt-e4b")
            self.assertEqual(body["input_tokens"], 100)
            self.assertEqual(body["output_tokens"], 200)
            self.assertEqual(body["total_tokens"], 300)
            seen_usage_ids.add(body["usage_id"])

        self.assertEqual(len(seen_usage_ids), 1)

    def test_does_not_retry_4xx_on_usage_endpoint(self) -> None:
        attempts = 0

        def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            return httpx.Response(401)

        config = AppConfig(
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_max_retries=3,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            event = reporter.build_usage_event(
                agent_id="planning_agent",
                task_id="t-401",
                model_name="nvidia/nemotron-3.5-bolt-e4b",
                input_tokens=10,
                output_tokens=20,
                total_tokens=30,
            )
            result = reporter.report_token_usage(event)

        self.assertFalse(result.delivered)
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.attempts, 1)
        self.assertEqual(attempts, 1)


class TestTokenUsageAsyncReporter(unittest.IsolatedAsyncioTestCase):
    """Async tests for TokenUsageEvent reporting and retry idempotency."""

    async def test_async_token_usage_delivery_reuses_usage_id(self) -> None:
        bodies: list[dict[str, object]] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            bodies.append(json.loads(request.content.decode("utf-8")))
            if len(bodies) == 1:
                raise httpx.ConnectError("transient", request=request)
            return httpx.Response(200)

        config = AppConfig(
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_api_key="async-key",
            control_tower_auth_header="X-API-Key",
            control_tower_max_retries=2,
            control_tower_retry_delay_seconds=0.0,
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, async_client=client)
            event = reporter.build_usage_event(
                agent_id="architecture_agent",
                task_id="async-t1",
                workflow_id=None,
                model_name="nvidia/nemotron-3.5-bolt-e4b",
                input_tokens=50,
                output_tokens=75,
                total_tokens=125,
            )
            result = await reporter.report_token_usage_async(event)

        self.assertTrue(result.delivered)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(len(bodies), 2)
        self.assertEqual(bodies[0]["usage_id"], bodies[1]["usage_id"])
        self.assertIsNone(bodies[0]["workflow_id"])


class TestAgentTokenUsageIntegration(unittest.TestCase):
    """End-to-end mocked tests for BaseAgent and all three specialized agents."""

    def setUp(self) -> None:
        clear_shared_llm_cache()

    def tearDown(self) -> None:
        clear_shared_llm_cache()

    def test_usage_telemetry_failure_does_not_interrupt_agent_execution(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/usage":
                raise httpx.ConnectError("usage backend down", request=request)
            return httpx.Response(200)

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(
            content="ok",
            usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            response_metadata={"model_name": "nvidia/nemotron-3.5-bolt-e4b"},
        )

        config = AppConfig(
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_events_enabled=True,
            control_tower_usage_enabled=True,
            control_tower_max_retries=1,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            with DummyTrackedAgent(
                "dummy_agent",
                "Dummy",
                config=config,
                llm=mock_llm,
                event_reporter=reporter,
            ) as agent:
                output = agent.run(
                    {
                        "task_id": "external-task-xyz",
                        "workflow_id": "external-wf-xyz",
                        "payload": {"prompt": "hello"},
                    }
                )

        self.assertEqual(output.status, "completed")
        self.assertEqual(output.result, {"reply": "ok"})
        self.assertIsNone(output.error)

    def test_separate_invocations_generate_distinct_usage_ids(self) -> None:
        captured_usage: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/usage":
                captured_usage.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200)

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(
            content="ok",
            usage_metadata={"input_tokens": 5, "output_tokens": 5, "total_tokens": 10},
        )
        config = AppConfig(
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_events_enabled=False,
            control_tower_usage_enabled=True,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            with DummyTrackedAgent(
                "dummy_agent",
                "Dummy",
                config=config,
                llm=mock_llm,
                event_reporter=reporter,
            ) as agent:
                agent.run({"task_id": "t-1", "payload": {"prompt": "first"}})
                agent.run({"task_id": "t-1", "payload": {"prompt": "second"}})

        self.assertEqual(len(captured_usage), 2)
        self.assertNotEqual(captured_usage[0]["usage_id"], captured_usage[1]["usage_id"])

    @patch("agents.common.llm.ChatNVIDIA")
    def test_all_three_specialized_agents_report_separate_usage_and_events(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = [
            AIMessage(
                content=_sample_srs_json(),
                usage_metadata={
                    "input_tokens": 100,
                    "output_tokens": 200,
                    "total_tokens": 300,
                },
                response_metadata={"model_name": "nvidia/nemotron-3.5-bolt-e4b"},
            ),
            AIMessage(
                content=_sample_plan_json(),
                response_metadata={
                    "model_name": "nvidia/nemotron-3.5-bolt-e4b",
                    "token_usage": {
                        "prompt_tokens": 150,
                        "completion_tokens": 250,
                        "total_tokens": 400,
                    },
                },
            ),
            AIMessage(
                content=_sample_architecture_json(),
                usage_metadata={
                    "input_tokens": 220,
                    "output_tokens": 380,
                    "total_tokens": 600,
                },
                response_metadata={"model_name": "nvidia/nemotron-3.5-bolt-e4b"},
            ),
        ]
        mock_chat_nvidia.return_value = mock_llm

        lifecycle_events: list[dict[str, object]] = []
        usage_events: list[tuple[dict[str, str], dict[str, object]]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content.decode("utf-8"))
            if request.url.path == "/api/v1/usage":
                usage_events.append((dict(request.headers), body))
            elif request.url.path == "/events":
                lifecycle_events.append(body)
            return httpx.Response(201)

        config = AppConfig(
            nvidia_api_key="nvapi-mock-key",
            control_tower_base_url="http://127.0.0.1:8000",
            control_tower_events_path="/events",
            control_tower_usage_path="/api/v1/usage",
            control_tower_events_enabled=True,
            control_tower_usage_enabled=True,
            control_tower_api_key="nexus-backend-key",
            control_tower_auth_header="X-API-Key",
            control_tower_retry_delay_seconds=0.0,
        )

        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)

            with RequirementAnalysisAgent(config=config, event_reporter=reporter) as req_agent:
                req_out = req_agent.run(
                    {
                        "task_id": "req-101",
                        "workflow_id": "wf-nexus-101",
                        "payload": {"project_description": "Build an expense portal."},
                    }
                )

            with ProjectPlanningAgent(config=config, event_reporter=reporter) as plan_agent:
                plan_out = plan_agent.run(
                    {
                        "task_id": "plan-101",
                        "workflow_id": "wf-nexus-101",
                        "dependencies": ["requirement_agent"],
                        "payload": {"srs": req_out.result["srs"]},
                    }
                )

            with ArchitectureDesignAgent(config=config, event_reporter=reporter) as arch_agent:
                arch_out = arch_agent.run(
                    {
                        "task_id": "arch-101",
                        "workflow_id": "wf-nexus-101",
                        "dependencies": ["requirement_agent", "planning_agent"],
                        "payload": {
                            "srs": req_out.result["srs"],
                            "project_plan": plan_out.result["project_plan"],
                        },
                    }
                )

        self.assertEqual(req_out.status, "completed")
        self.assertEqual(plan_out.status, "completed")
        self.assertEqual(arch_out.status, "completed")

        # Lifecycle events remain strictly 9-field AgentEvents.
        self.assertEqual(len(lifecycle_events), 6)
        for ev in lifecycle_events:
            self.assertEqual(set(ev.keys()), EXPECTED_EVENT_FIELDS)

        # Token usage events sent separately to /api/v1/usage with X-API-Key.
        self.assertEqual(len(usage_events), 3)
        expected = [
            ("requirement_agent", "req-101", 100, 200, 300),
            ("planning_agent", "plan-101", 150, 250, 400),
            ("architecture_agent", "arch-101", 220, 380, 600),
        ]
        for (headers, body), (aid, tid, inp, out, tot) in zip(usage_events, expected):
            self.assertEqual(headers.get("x-api-key"), "nexus-backend-key")
            self.assertEqual(set(body.keys()), EXPECTED_USAGE_FIELDS)
            self.assertEqual(body["agent_id"], aid)
            self.assertEqual(body["task_id"], tid)
            self.assertEqual(body["workflow_id"], "wf-nexus-101")
            self.assertEqual(body["model_name"], "nvidia/nemotron-3.5-bolt-e4b")
            self.assertEqual(body["input_tokens"], inp)
            self.assertEqual(body["output_tokens"], out)
            self.assertEqual(body["total_tokens"], tot)


if __name__ == "__main__":
    unittest.main()
