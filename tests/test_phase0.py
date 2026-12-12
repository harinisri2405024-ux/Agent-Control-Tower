"""Unit tests for Phase 0 Agent Control Tower foundation components."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx

from agents.common.base_agent import AgentInput, AgentOutput, BaseAgent
from agents.common.config import AppConfig, ConfigurationError, load_config
from agents.common.event_reporter import EventReporter, EventType
from agents.common.llm import (
    LLMClientError,
    LLMConfig,
    create_llm_client,
    invoke_llm,
)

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


class DummySuccessAgent(BaseAgent):
    """Minimal concrete BaseAgent used to verify lifecycle behavior."""

    def execute(self, agent_input: AgentInput) -> dict[str, object]:
        return {"echo": agent_input.payload.get("text", "")}


class DummyFailingAgent(BaseAgent):
    """Concrete BaseAgent that raises an error during execution."""

    def execute(self, agent_input: AgentInput) -> dict[str, object]:
        raise RuntimeError("Simulated execution failure")


class TestConfigLoading(unittest.TestCase):
    """Tests for environment and .env configuration loading."""

    def test_load_config_from_dotenv_file(self) -> None:
        env_keys = (
            "NVIDIA_API_KEY",
            "NVIDIA_MODEL",
            "NVIDIA_BASE_URL",
            "NVIDIA_TEMPERATURE",
            "NVIDIA_MAX_TOKENS",
            "CONTROL_TOWER_BASE_URL",
            "CONTROL_TOWER_EVENTS_PATH",
            "CONTROL_TOWER_TIMEOUT_SECONDS",
            "CONTROL_TOWER_EVENTS_ENABLED",
            "APP_ENV",
            "LOG_LEVEL",
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text(
                "\n".join(
                    [
                        "NVIDIA_API_KEY=nvapi-test-123",
                        "NVIDIA_MODEL=nvidia/llama-3.1-nemotron-70b-instruct",
                        "NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1",
                        "NVIDIA_TEMPERATURE=0.4",
                        "NVIDIA_MAX_TOKENS=1024",
                        "CONTROL_TOWER_BASE_URL=http://127.0.0.1:9000",
                        "CONTROL_TOWER_EVENTS_PATH=/api/events",
                        "CONTROL_TOWER_TIMEOUT_SECONDS=5.5",
                        "CONTROL_TOWER_EVENTS_ENABLED=false",
                        "APP_ENV=test",
                        "LOG_LEVEL=DEBUG",
                    ]
                ),
                encoding="utf-8",
            )
            cleaned_env = {k: v for k, v in os.environ.items() if k not in env_keys}
            with patch.dict(os.environ, cleaned_env, clear=True):
                config = load_config(dotenv_path=env_file, override=True)

        self.assertEqual(config.require_nvidia_api_key(), "nvapi-test-123")
        self.assertEqual(config.nvidia_model, "nvidia/llama-3.1-nemotron-70b-instruct")
        self.assertEqual(config.nvidia_base_url, "https://integrate.api.nvidia.com/v1")
        self.assertEqual(config.nvidia_temperature, 0.4)
        self.assertEqual(config.nvidia_max_tokens, 1024)
        self.assertEqual(config.events_url, "http://127.0.0.1:9000/api/events")
        self.assertEqual(config.control_tower_timeout_seconds, 5.5)
        self.assertFalse(config.control_tower_events_enabled)
        self.assertEqual(config.app_env, "test")
        self.assertEqual(config.log_level, "DEBUG")

    def test_missing_api_key_raises_configuration_error(self) -> None:
        config = AppConfig(nvidia_api_key=None)
        with self.assertRaises(ConfigurationError):
            config.require_nvidia_api_key()

        with patch.dict(os.environ, {"NVIDIA_API_KEY": "   "}, clear=False):
            blank_config = load_config(override=False)
            with self.assertRaises(ConfigurationError):
                blank_config.require_nvidia_api_key()


class TestLLMConfiguration(unittest.TestCase):
    """Tests for NVIDIA Nemotron LLM configuration and error handling."""

    def test_create_llm_client_missing_key_raises_configuration_error(self) -> None:
        config = AppConfig(nvidia_api_key=None)
        with self.assertRaises(ConfigurationError):
            create_llm_client(config=config)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_create_llm_client_initializes_with_expected_args(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_instance = MagicMock()
        mock_chat_nvidia.return_value = mock_instance

        config = AppConfig(
            nvidia_api_key="nvapi-mock-key",
            nvidia_model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_temperature=0.3,
            nvidia_max_tokens=1500,
        )
        overrides = LLMConfig(temperature=0.1, top_p=0.9)

        client = create_llm_client(config=config, llm_config=overrides)

        self.assertIs(client, mock_instance)
        mock_chat_nvidia.assert_called_once_with(
            model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_api_key="nvapi-mock-key",
            temperature=0.1,
            max_completion_tokens=1500,
            top_p=0.9,
        )

    @patch("agents.common.llm.ChatNVIDIA", side_effect=ConnectionError("network down"))
    def test_create_llm_client_wraps_connection_errors(
        self, _mock_chat_nvidia: MagicMock
    ) -> None:
        config = AppConfig(nvidia_api_key="nvapi-mock-key")
        with self.assertRaises(LLMClientError):
            create_llm_client(config=config)

    def test_invoke_llm_wraps_runtime_errors(self) -> None:
        mock_client = MagicMock()
        mock_client.invoke.side_effect = TimeoutError("upstream timeout")
        with self.assertRaises(LLMClientError):
            invoke_llm(mock_client, [{"role": "user", "content": "hello"}])


class TestEventReporter(unittest.TestCase):
    """Tests for Control Tower EventReporter schema and HTTPX failure handling."""

    def test_event_payload_matches_common_schema(self) -> None:
        reporter = EventReporter(
            endpoint_url="http://control-tower.local/events",
            enabled=True,
        )

        started = reporter.build_event(
            agent_id="requirement_agent",
            task_id="task-1",
            workflow_id="wf-1",
            event_type=EventType.TASK_STARTED,
            status="started",
            message="Started requirement analysis",
            dependencies=["init"],
        )
        serialized = reporter.serialize_event(started)

        self.assertEqual(set(serialized.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(serialized["agent_id"], "requirement_agent")
        self.assertEqual(serialized["task_id"], "task-1")
        self.assertEqual(serialized["workflow_id"], "wf-1")
        self.assertEqual(serialized["status"], "started")
        self.assertEqual(serialized["event_type"], "task_started")
        self.assertEqual(serialized["message"], "Started requirement analysis")
        self.assertIsNone(serialized["error"])
        self.assertEqual(serialized["dependencies"], ["init"])
        self.assertIsInstance(serialized["timestamp"], str)

        completed = reporter.build_event(
            agent_id="requirement_agent",
            task_id="task-1",
            workflow_id="wf-1",
            event_type=EventType.TASK_COMPLETED,
            status="completed",
            message="Completed requirement analysis",
        )
        failed = reporter.build_event(
            agent_id="requirement_agent",
            task_id="task-1",
            workflow_id="wf-1",
            event_type=EventType.TASK_FAILED,
            status="failed",
            message="Failed requirement analysis",
            error="boom",
        )
        self.assertEqual(
            set(reporter.serialize_event(completed).keys()), EXPECTED_EVENT_FIELDS
        )
        self.assertEqual(
            reporter.serialize_event(completed)["event_type"], "task_completed"
        )
        self.assertEqual(
            set(reporter.serialize_event(failed).keys()), EXPECTED_EVENT_FIELDS
        )
        self.assertEqual(reporter.serialize_event(failed)["event_type"], "task_failed")

    def test_event_reporter_sends_event_successfully(self) -> None:
        captured_payloads: list[bytes] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured_payloads.append(request.content)
            return httpx.Response(202, json={"accepted": True})

        transport = httpx.MockTransport(handler)
        with httpx.Client(transport=transport) as client:
            reporter = EventReporter(
                endpoint_url="http://control-tower.local/events",
                client=client,
            )
            result = reporter.report_task_completed(
                agent_id="coding_agent",
                task_id="task-42",
                workflow_id="wf-9",
            )

        self.assertTrue(result.delivered)
        self.assertEqual(result.status_code, 202)
        self.assertEqual(result.event.event_type, EventType.TASK_COMPLETED)
        self.assertEqual(len(captured_payloads), 1)

    def test_event_reporter_handles_connection_failure_gracefully(self) -> None:
        def failing_handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("Connection refused", request=request)

        transport = httpx.MockTransport(failing_handler)
        with httpx.Client(transport=transport) as client:
            reporter = EventReporter(
                endpoint_url="http://unreachable.local/events",
                client=client,
            )
            result = reporter.report_task_failed(
                agent_id="testing_agent",
                task_id="task-99",
                error="AssertionError: expected 200",
            )

        self.assertFalse(result.delivered)
        self.assertIsNone(result.status_code)
        self.assertIn("Failed to connect to Control Tower", result.error or "")

    def test_event_reporter_handles_http_status_error_gracefully(self) -> None:
        def error_handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, text="Service Unavailable")

        transport = httpx.MockTransport(error_handler)
        with httpx.Client(transport=transport) as client:
            reporter = EventReporter(
                endpoint_url="http://control-tower.local/events",
                client=client,
            )
            result = reporter.report_task_started(
                agent_id="security_agent",
                task_id="task-7",
            )

        self.assertFalse(result.delivered)
        self.assertEqual(result.status_code, 503)
        self.assertIn("HTTP 503", result.error or "")


class TestBaseAgent(unittest.TestCase):
    """Tests for BaseAgent initialization, execution, and lifecycle reporting."""

    def test_base_agent_initialization_and_successful_run(self) -> None:
        emitted_events: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(request.content.decode("utf-8"))
            return httpx.Response(200)

        config = AppConfig(control_tower_events_enabled=True)
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            agent = DummySuccessAgent(
                agent_id="dummy_agent",
                name="Dummy Agent",
                description="Test agent",
                config=config,
                event_reporter=reporter,
            )

            output = agent.run(
                {
                    "task_id": "t-100",
                    "workflow_id": "wf-100",
                    "payload": {"text": "hello"},
                    "dependencies": ["dep-1"],
                }
            )

        self.assertIsInstance(output, AgentOutput)
        self.assertEqual(output.status, "completed")
        self.assertEqual(output.result, {"echo": "hello"})
        self.assertIsNone(output.error)
        self.assertEqual(len(emitted_events), 2)
        started_payload = json.loads(emitted_events[0])
        completed_payload = json.loads(emitted_events[1])
        self.assertEqual(set(started_payload.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(set(completed_payload.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(started_payload["event_type"], "task_started")
        self.assertEqual(completed_payload["event_type"], "task_completed")

    def test_base_agent_run_handles_execution_exception(self) -> None:
        emitted_events: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(request.content.decode("utf-8"))
            return httpx.Response(200)

        config = AppConfig(control_tower_events_enabled=True)
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            reporter = EventReporter(config=config, client=client)
            agent = DummyFailingAgent(
                agent_id="failing_agent",
                name="Failing Agent",
                config=config,
                event_reporter=reporter,
            )
            output = agent.run({"task_id": "t-200"})

        self.assertEqual(output.status, "failed")
        self.assertIn("Simulated execution failure", output.error or "")
        self.assertEqual(len(emitted_events), 2)
        started_payload = json.loads(emitted_events[0])
        failed_payload = json.loads(emitted_events[1])
        self.assertEqual(set(started_payload.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(set(failed_payload.keys()), EXPECTED_EVENT_FIELDS)
        self.assertEqual(started_payload["event_type"], "task_started")
        self.assertEqual(failed_payload["event_type"], "task_failed")


if __name__ == "__main__":
    unittest.main()
