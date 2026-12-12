"""Unit tests for Phase 2 shared NVIDIA Nemotron model architecture."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from pydantic import ValidationError

from agents.common.base_agent import AgentInput, BaseAgent
from agents.common.config import AppConfig, ConfigurationError, load_config
from agents.common.llm import (
    LLMClientError,
    LLMConfig,
    clear_shared_llm_cache,
    get_shared_llm_client,
    verify_llm_connection,
)


class SpecializedAgentStub(BaseAgent):
    """Lightweight BaseAgent subclass for testing shared LLM reuse and isolation."""

    def execute(self, agent_input: AgentInput) -> dict[str, object]:
        return {"agent": self.agent_id, "payload": agent_input.payload}


class TestSharedNemotronArchitecture(unittest.TestCase):
    """Tests for shared client caching, lazy init, cache clearing, and isolation."""

    def setUp(self) -> None:
        clear_shared_llm_cache()

    def tearDown(self) -> None:
        clear_shared_llm_cache()

    @patch("agents.common.llm.ChatNVIDIA")
    def test_shared_client_initialization_and_caching(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        shared_instance = MagicMock(name="SharedNemotronClient")
        mock_chat_nvidia.return_value = shared_instance

        config = AppConfig(
            nvidia_api_key="nvapi-shared-test-key",
            nvidia_model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_temperature=0.2,
            nvidia_max_tokens=2048,
        )

        client_one = get_shared_llm_client(config=config)
        client_two = get_shared_llm_client(config=config)

        self.assertIs(client_one, shared_instance)
        self.assertIs(client_one, client_two)
        mock_chat_nvidia.assert_called_once_with(
            model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_api_key="nvapi-shared-test-key",
            temperature=0.2,
            max_completion_tokens=2048,
        )

    @patch("agents.common.llm.ChatNVIDIA")
    def test_lazy_init_and_reuse_across_independent_agents(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_chat_nvidia.side_effect = lambda **_kwargs: MagicMock()
        config = AppConfig(
            nvidia_api_key="nvapi-shared-test-key",
            control_tower_events_enabled=False,
        )

        def tool_req_parser() -> str:
            return "req"

        def tool_plan_builder() -> str:
            return "plan"

        agent_a = SpecializedAgentStub(
            agent_id="requirement_agent",
            name="Requirement Analysis Agent",
            system_prompt="Analyze software requirements.",
            tools=[tool_req_parser],
            config=config,
        )
        agent_b = SpecializedAgentStub(
            agent_id="planning_agent",
            name="Project Planning Agent",
            system_prompt="Create delivery milestones.",
            tools=[tool_plan_builder],
            config=config,
        )

        # Lazy initialization: ChatNVIDIA is not called until get_llm() is invoked.
        mock_chat_nvidia.assert_not_called()

        llm_a = agent_a.get_llm()
        llm_b = agent_b.get_llm()

        self.assertIs(llm_a, llm_b)
        mock_chat_nvidia.assert_called_once()

        # Agents keep independent prompts and tools while sharing the same model client.
        self.assertEqual(agent_a.get_system_prompt(), "Analyze software requirements.")
        self.assertEqual(agent_b.get_system_prompt(), "Create delivery milestones.")
        self.assertEqual(agent_a.get_tools(), [tool_req_parser])
        self.assertEqual(agent_b.get_tools(), [tool_plan_builder])

        # Mutating a returned tool list does not alter the agent's internal tools.
        returned_tools = agent_a.get_tools()
        returned_tools.append("extra")
        self.assertEqual(agent_a.get_tools(), [tool_req_parser])

    @patch("agents.common.llm.ChatNVIDIA")
    def test_clear_shared_llm_cache_forces_new_client(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        first_client = MagicMock(name="Client1")
        second_client = MagicMock(name="Client2")
        mock_chat_nvidia.side_effect = [first_client, second_client]

        config = AppConfig(nvidia_api_key="nvapi-shared-test-key")

        resolved_first = get_shared_llm_client(config=config)
        clear_shared_llm_cache()
        resolved_second = get_shared_llm_client(config=config)

        self.assertIs(resolved_first, first_client)
        self.assertIs(resolved_second, second_client)
        self.assertIsNot(resolved_first, resolved_second)
        self.assertEqual(mock_chat_nvidia.call_count, 2)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_different_configurations_do_not_reuse_incompatible_client(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_chat_nvidia.side_effect = lambda **_kwargs: MagicMock()

        base_config = AppConfig(
            nvidia_api_key="nvapi-key-1",
            nvidia_model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_temperature=0.2,
        )
        different_temp_config = AppConfig(
            nvidia_api_key="nvapi-key-1",
            nvidia_model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_temperature=0.7,
        )
        different_model_override = LLMConfig(model="nvidia/nemotron-4-340b-instruct")
        different_key_config = AppConfig(
            nvidia_api_key="nvapi-key-2",
            nvidia_model="nvidia/llama-3.1-nemotron-70b-instruct",
            nvidia_temperature=0.2,
        )

        c1 = get_shared_llm_client(config=base_config)
        c2 = get_shared_llm_client(config=different_temp_config)
        c3 = get_shared_llm_client(config=base_config, llm_config=different_model_override)
        c4 = get_shared_llm_client(config=different_key_config)

        self.assertEqual(len({id(c1), id(c2), id(c3), id(c4)}), 4)
        self.assertEqual(mock_chat_nvidia.call_count, 4)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_verify_llm_connection_with_mocked_client(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_client = MagicMock()
        mock_client.invoke.return_value = MagicMock(content="Nemotron OK")
        mock_chat_nvidia.return_value = mock_client

        config = AppConfig(nvidia_api_key="nvapi-shared-test-key")
        reply = verify_llm_connection(config=config, prompt="ping")

        self.assertEqual(reply, "Nemotron OK")
        mock_client.invoke.assert_called_once_with("ping")

    @patch("agents.common.llm.ChatNVIDIA")
    def test_verify_llm_connection_wraps_api_errors(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_client = MagicMock()
        mock_client.invoke.side_effect = RuntimeError("401 Unauthorized")
        mock_chat_nvidia.return_value = mock_client

        config = AppConfig(nvidia_api_key="nvapi-shared-test-key")
        with self.assertRaises(LLMClientError):
            verify_llm_connection(config=config)


class TestNvidiaConfigurationValidation(unittest.TestCase):
    """Tests for missing API key handling, secret protection, and config validation."""

    def test_missing_blank_and_placeholder_api_keys_rejected(self) -> None:
        for bad_key in (None, "", "   ", "your_nvidia_api_key_here"):
            with self.subTest(bad_key=bad_key):
                config = AppConfig(nvidia_api_key=bad_key)
                with self.assertRaises(ConfigurationError):
                    config.require_nvidia_api_key()
                with self.assertRaises(ConfigurationError):
                    get_shared_llm_client(config=config)

    def test_api_key_is_masked_in_config_representation(self) -> None:
        secret = "nvapi-super-secret-value-12345"
        config = AppConfig(nvidia_api_key=secret)
        self.assertNotIn(secret, repr(config))
        self.assertNotIn(secret, str(config))

    def test_invalid_model_or_hyperparameters_raise_validation_errors(self) -> None:
        with self.assertRaises(ValidationError):
            AppConfig(nvidia_model="   ")
        with self.assertRaises(ValidationError):
            AppConfig(nvidia_temperature=-0.1)
        with self.assertRaises(ValidationError):
            AppConfig(nvidia_temperature=2.5)
        with self.assertRaises(ValidationError):
            AppConfig(nvidia_max_tokens=0)
        with self.assertRaises(ValidationError):
            LLMConfig(top_p=1.5)

    def test_load_config_rejects_invalid_numeric_env_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text("NVIDIA_TEMPERATURE=not_a_float\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ConfigurationError):
                    load_config(dotenv_path=env_file, override=True)

    def test_load_config_clears_blank_nvidia_base_url_from_environ(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            env_file = Path(tmp_dir) / ".env"
            env_file.write_text(
                "NVIDIA_API_KEY=nvapi-test\nNVIDIA_BASE_URL=\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                config = load_config(dotenv_path=env_file, override=True)
                self.assertIsNone(config.nvidia_base_url)
                self.assertNotIn("NVIDIA_BASE_URL", os.environ)


if __name__ == "__main__":
    unittest.main()
