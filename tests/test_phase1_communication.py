"""Unit tests for Phase 1 Agent Control Tower communication integration."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from agents.common.base_agent import AgentInput, BaseAgent
from agents.common.config import AppConfig, ConfigurationError, load_config
from agents.common.event_reporter import EventReporter, EventType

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


class SampleAgent(BaseAgent):
    """Concrete BaseAgent used to verify cleanup and Phase 1 communication."""

    def execute(self, agent_input: AgentInput) -> dict[str, object]:
        return {"processed": agent_input.payload}


class TestPhase1Configuration(unittest.TestCase):
    """Tests for Phase 1 communication and retry configuration."""

    def test_backward_compatible_defaults_when_new_vars_unset(self) -> None:
        env_keys = (
            "CONTROL_TOWER_API_KEY",
            "CONTROL_TOWER_AUTH_HEADER",
            "CONTROL_TOWER_AUTH_SCHEME",
            "CONTROL_TOWER_MAX_RETRIES",
            "CONTROL_TOWER_RETRY_DELAY_SECONDS",
        )
        cleaned_env = {k: v for k, v in os.environ.items() if k not in env_keys}
        with tempfile.TemporaryDirectory() as tmp_dir:
            empty_env = Path(tmp_dir) / ".env"
            empty_env.write_text("", encoding="utf-8")
            with patch.dict(os.environ, cleaned_env, clear=True):
                config = load_config(dotenv_path=empty_env, override=True)

        self.assertIsNone(config.control_tower_api_key)
        self.assertIsNone(config.control_tower_auth_header)
        self.assertIsNone(config.control_tower_auth_scheme)
        self.assertEqual(config.control_tower_max_retries, 3)
        self.assertEqual(config.control_tower_retry_delay_seconds, 0.5)
        self.assertEqual(config.build_control_tower_auth_headers(), {})

    def test_loads_optional_auth_and_retry_settings_from_dotenv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text(
                "\n".join(
                    [
                        "CONTROL_TOWER_BASE_URL=http://127.0.0.1:8080",
                        "CONTROL_TOWER_EVENTS_PATH=/api/events",
                        "CONTROL_TOWER_MAX_RETRIES=2",
                        "CONTROL_TOWER_RETRY_DELAY_SECONDS=0.1",
                        "CONTROL_TOWER_API_KEY=secret-token",
                        "CONTROL_TOWER_AUTH_HEADER=Authorization",
                        "CONTROL_TOWER_AUTH_SCHEME=Bearer",
                    ]
                ),
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                config = load_config(dotenv_path=env_file, override=True)

        self.assertEqual(config.events_url, "http://127.0.0.1:8080/api/events")
        self.assertEqual(config.control_tower_max_retries, 2)
        self.assertEqual(config.control_tower_retry_delay_seconds, 0.1)
        self.assertEqual(
            config.build_control_tower_auth_headers(),
            {"Authorization": "Bearer secret-token"},
        )

    def test_api_key_without_auth_header_raises_configuration_error(self) -> None:
        config = AppConfig(control_tower_api_key="secret-token")
        with self.assertRaises(ConfigurationError):
            config.build_control_tower_auth_headers()


class TestPhase1SyncCommunication(unittest.TestCase):
    """Synchronous HTTPX delivery, retry, auth, and schema tests."""

    def test_successful_delivery_and_exact_nine_field_payload(self) -> None:
        received_requests: list[tuple[dict[str, str], dict[str, object]]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content.decode("utf-8"))
            received_requests.append((dict(request.headers), body))
            return httpx.Response(200)

        config = AppConfig(
            control_tower_base_url="http://control-tower.local",
            control_tower_events_path="/ingest",
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            result = reporter.report_task_started(
                agent_id="requirement_agent",
                task_id="task-101",
                workflow_id="wf-101",
                dependencies=["seed"],
            )

        self.assertTrue(result.delivered)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.attempts, 1)
        self.assertEqual(len(received_requests), 1)

        headers, body = received_requests[0]
        self.assertNotIn("authorization", headers)
        self.assertNotIn("x-api-key", headers)
        self.assertEqual(set(body.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(body["event_type"], EventType.TASK_STARTED.value)
        self.assertEqual(body["agent_id"], "requirement_agent")
        self.assertEqual(body["task_id"], "task-101")
        self.assertEqual(body["workflow_id"], "wf-101")
        self.assertEqual(body["status"], "started")
        self.assertEqual(body["dependencies"], ["seed"])

    def test_optional_authentication_header_sent_when_configured(self) -> None:
        captured_headers: list[dict[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured_headers.append(dict(request.headers))
            return httpx.Response(202)

        config = AppConfig(
            control_tower_api_key="ct-key-999",
            control_tower_auth_header="X-API-Key",
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            result = reporter.report_task_completed(
                agent_id="planning_agent",
                task_id="task-2",
            )

        self.assertTrue(result.delivered)
        self.assertEqual(captured_headers[0].get("x-api-key"), "ct-key-999")

    def test_retries_on_network_failure_and_recovers(self) -> None:
        attempts = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise httpx.ConnectError("Temporary connection reset", request=request)
            return httpx.Response(200)

        config = AppConfig(
            control_tower_max_retries=3,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            result = reporter.report_task_started(
                agent_id="coding_agent",
                task_id="task-3",
            )

        self.assertTrue(result.delivered)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(attempts, 3)

    def test_network_failure_exhausts_retries(self) -> None:
        attempts = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            raise httpx.ReadTimeout("Timed out", request=request)

        config = AppConfig(
            control_tower_max_retries=2,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            result = reporter.report_task_failed(
                agent_id="coding_agent",
                task_id="task-4",
                error="Upstream error",
            )

        self.assertFalse(result.delivered)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(attempts, 3)
        self.assertIsNone(result.status_code)

    def test_retries_on_http_5xx_and_recovers(self) -> None:
        attempts = 0

        def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                return httpx.Response(503)
            if attempts == 2:
                return httpx.Response(502)
            return httpx.Response(201)

        config = AppConfig(
            control_tower_max_retries=2,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            result = reporter.report_task_completed(
                agent_id="testing_agent",
                task_id="task-5",
            )

        self.assertTrue(result.delivered)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(attempts, 3)

    def test_does_not_retry_http_4xx_client_errors(self) -> None:
        for status_code in (400, 401, 404):
            with self.subTest(status_code=status_code):
                attempts = 0

                def handler(_request: httpx.Request) -> httpx.Response:
                    nonlocal attempts
                    attempts += 1
                    return httpx.Response(status_code)

                config = AppConfig(
                    control_tower_max_retries=3,
                    control_tower_retry_delay_seconds=0.0,
                )
                with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                    reporter = EventReporter(config=config, client=client)
                    result = reporter.report_task_started(
                        agent_id="security_agent",
                        task_id=f"task-{status_code}",
                    )

                self.assertFalse(result.delivered)
                self.assertEqual(result.status_code, status_code)
                self.assertEqual(result.attempts, 1)
                self.assertEqual(attempts, 1)

    def test_base_agent_context_manager_and_close_cleanup(self) -> None:
        config = AppConfig(control_tower_events_enabled=False)
        with SampleAgent(
            agent_id="sample_agent",
            name="Sample Agent",
            config=config,
        ) as agent:
            client = agent.event_reporter._get_or_create_client()
            self.assertFalse(client.is_closed)
            output = agent.run({"task_id": "t-ctx", "payload": {"k": "v"}})
            self.assertEqual(output.status, "completed")

        self.assertTrue(client.is_closed)
        self.assertIsNone(agent.event_reporter._client)


class TestPhase1AsyncCommunication(unittest.IsolatedAsyncioTestCase):
    """Asynchronous HTTPX delivery, retry, auth, and cleanup tests."""

    async def test_async_delivery_and_nine_field_schema(self) -> None:
        captured_payloads: list[dict[str, object]] = []
        captured_headers: list[dict[str, str]] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            captured_headers.append(dict(request.headers))
            captured_payloads.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(202)

        config = AppConfig(
            control_tower_api_key="async-token",
            control_tower_auth_header="Authorization",
            control_tower_auth_scheme="Bearer",
            control_tower_retry_delay_seconds=0.0,
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, async_client=client)
            started = await reporter.report_task_started_async(
                agent_id="deployment_agent",
                task_id="task-async-1",
                workflow_id="wf-async",
                dependencies=["security_check"],
            )
            completed = await reporter.report_task_completed_async(
                agent_id="deployment_agent",
                task_id="task-async-1",
                workflow_id="wf-async",
            )
            failed = await reporter.report_task_failed_async(
                agent_id="deployment_agent",
                task_id="task-async-2",
                error="Rollout aborted",
            )

        self.assertTrue(started.delivered)
        self.assertTrue(completed.delivered)
        self.assertTrue(failed.delivered)
        self.assertEqual(
            captured_headers[0].get("authorization"), "Bearer async-token"
        )
        self.assertEqual(len(captured_payloads), 3)
        for payload, expected_type in zip(
            captured_payloads,
            ("task_started", "task_completed", "task_failed"),
        ):
            self.assertEqual(set(payload.keys()), EXPECTED_EVENT_FIELDS)
            self.assertEqual(payload["event_type"], expected_type)

    async def test_async_retries_5xx_and_network_errors_but_not_4xx(self) -> None:
        attempts = 0

        async def retry_handler(request: httpx.Request) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise httpx.ConnectError("Refused", request=request)
            if attempts == 2:
                return httpx.Response(500)
            return httpx.Response(200)

        config = AppConfig(
            control_tower_max_retries=2,
            control_tower_retry_delay_seconds=0.0,
        )
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(retry_handler)
        ) as client:
            reporter = EventReporter(config=config, async_client=client)
            ok_result = await reporter.report_task_started_async(
                agent_id="monitoring_agent",
                task_id="task-async-retry",
            )

        self.assertTrue(ok_result.delivered)
        self.assertEqual(ok_result.attempts, 3)

        client_err_attempts = 0

        async def client_err_handler(_request: httpx.Request) -> httpx.Response:
            nonlocal client_err_attempts
            client_err_attempts += 1
            return httpx.Response(401)

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(client_err_handler)
        ) as client:
            reporter = EventReporter(config=config, async_client=client)
            err_result = await reporter.report_task_started_async(
                agent_id="monitoring_agent",
                task_id="task-async-401",
            )

        self.assertFalse(err_result.delivered)
        self.assertEqual(err_result.status_code, 401)
        self.assertEqual(err_result.attempts, 1)
        self.assertEqual(client_err_attempts, 1)

    async def test_async_context_manager_closes_owned_async_client(self) -> None:
        config = AppConfig(control_tower_events_enabled=False)
        async with SampleAgent(
            agent_id="async_sample_agent",
            name="Async Sample Agent",
            config=config,
        ) as agent:
            async_client = agent.event_reporter._get_or_create_async_client()
            self.assertFalse(async_client.is_closed)

        self.assertTrue(async_client.is_closed)
        self.assertIsNone(agent.event_reporter._async_client)


if __name__ == "__main__":
    unittest.main()
