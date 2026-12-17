"""Common base structure and lifecycle handling for all specialized agents."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional, Sequence
from uuid import uuid4

from pydantic import BaseModel, Field, ValidationError, field_validator

from agents.common.config import AppConfig, get_config
from agents.common.event_reporter import EventReporter
from agents.common.llm import (
    LLMConfig,
    extract_token_usage,
    get_shared_llm_client,
    invoke_llm,
)

logger = logging.getLogger(__name__)


class AgentInput(BaseModel):
    """Standardized input payload accepted by all Control Tower agents."""

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_id: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    dependencies: list[str] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)

    @field_validator("task_id")
    @classmethod
    def _require_non_empty_task_id(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("task_id must not be empty.")
        return stripped


class AgentOutput(BaseModel):
    """Standardized output payload produced by all Control Tower agents."""

    agent_id: str
    task_id: str
    workflow_id: Optional[str] = None
    status: str
    result: dict[str, Any] = Field(default_factory=dict)
    message: str = ""
    error: Optional[str] = None


class BaseAgent(ABC):
    """Abstract base class defining the common interface for specialized agents."""

    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str = "",
        *,
        system_prompt: str = "",
        tools: Optional[Sequence[Any]] = None,
        config: Optional[AppConfig] = None,
        llm_config: Optional[LLMConfig] = None,
        llm: Optional[Any] = None,
        event_reporter: Optional[EventReporter] = None,
    ) -> None:
        if not agent_id or not agent_id.strip():
            raise ValueError("agent_id must not be empty.")
        if not name or not name.strip():
            raise ValueError("name must not be empty.")

        self.agent_id = agent_id.strip()
        self.name = name.strip()
        self.description = description.strip()
        self.system_prompt = system_prompt.strip()
        self.tools: list[Any] = list(tools) if tools is not None else []
        self.config = config or get_config()
        self.llm_config = llm_config
        self._llm = llm
        self.event_reporter = event_reporter or EventReporter(config=self.config)

    def get_system_prompt(self) -> str:
        """Return this specialized agent's system prompt and instructions."""
        return self.system_prompt

    def get_tools(self) -> list[Any]:
        """Return the tools and integrations configured for this agent."""
        return list(self.tools)

    def close(self) -> None:
        """Close resources held by the agent, including owned HTTPX clients."""
        self.event_reporter.close()

    async def aclose(self) -> None:
        """Asynchronously close resources held by the agent."""
        await self.event_reporter.aclose()

    def __enter__(self) -> "BaseAgent":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    async def __aenter__(self) -> "BaseAgent":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.aclose()

    def get_llm(self) -> Any:
        """Return the shared NVIDIA Nemotron LLM client, resolving it lazily on first use."""
        if self._llm is None:
            self._llm = get_shared_llm_client(
                config=self.config,
                llm_config=self.llm_config,
            )
        return self._llm

    def invoke_model(
        self,
        messages: Any,
        *,
        agent_input: Optional[AgentInput] = None,
    ) -> Any:
        """Invoke the shared LLM and safely report extracted token usage."""
        llm = self.get_llm()
        response = invoke_llm(llm, messages)
        self._report_response_usage(response=response, llm=llm, agent_input=agent_input)
        return response

    def _report_response_usage(
        self,
        *,
        response: Any,
        llm: Any,
        agent_input: Optional[AgentInput],
    ) -> None:
        """Extract token usage and report it without interrupting agent execution."""
        try:
            configured_model = getattr(llm, "model", None)
            default_model = (
                configured_model.strip()
                if isinstance(configured_model, str) and configured_model.strip()
                else self.config.nvidia_model
            )
            usage = extract_token_usage(response, default_model=default_model)
            if usage is None:
                return

            usage_event = self.event_reporter.build_usage_event(
                agent_id=self.agent_id,
                task_id=agent_input.task_id if agent_input is not None else "unknown",
                workflow_id=agent_input.workflow_id if agent_input is not None else None,
                model_name=usage.model_name,
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                total_tokens=usage.total_tokens,
            )
            self.event_reporter.report_token_usage(usage_event)
        except Exception as exc:
            logger.warning(
                "Token usage reporting failed for agent %s: %s", self.agent_id, exc
            )

    def validate_input(self, raw_input: AgentInput | dict[str, Any]) -> AgentInput:
        """Validate and normalize raw agent input into an AgentInput model."""
        if isinstance(raw_input, AgentInput):
            return raw_input
        if isinstance(raw_input, dict):
            return AgentInput(**raw_input)
        raise TypeError(
            f"Expected AgentInput or dict, got {type(raw_input).__name__}."
        )

    def format_output(
        self,
        agent_input: AgentInput,
        execution_result: dict[str, Any] | AgentOutput,
    ) -> AgentOutput:
        """Normalize an execute() return value into a completed AgentOutput."""
        if isinstance(execution_result, AgentOutput):
            return execution_result
        if isinstance(execution_result, dict):
            return AgentOutput(
                agent_id=self.agent_id,
                task_id=agent_input.task_id,
                workflow_id=agent_input.workflow_id,
                status="completed",
                result=execution_result,
                message=f"{self.name} completed task {agent_input.task_id}.",
            )
        raise TypeError(
            f"execute() must return dict or AgentOutput, got {type(execution_result).__name__}."
        )

    @abstractmethod
    def execute(self, agent_input: AgentInput) -> dict[str, Any] | AgentOutput:
        """Execute the agent's core task logic. Implemented by specialized agents."""

    def run(self, raw_input: AgentInput | dict[str, Any]) -> AgentOutput:
        """Validate input, emit lifecycle events, execute task, and handle errors."""
        try:
            agent_input = self.validate_input(raw_input)
        except (TypeError, ValidationError) as exc:
            error_msg = f"Invalid input for {self.agent_id}: {exc}"
            logger.error(error_msg)
            fallback_task_id = (
                raw_input.get("task_id", "unknown")
                if isinstance(raw_input, dict)
                else "unknown"
            )
            fallback_workflow_id = (
                raw_input.get("workflow_id") if isinstance(raw_input, dict) else None
            )
            return AgentOutput(
                agent_id=self.agent_id,
                task_id=str(fallback_task_id),
                workflow_id=fallback_workflow_id,
                status="failed",
                message=f"{self.name} failed input validation.",
                error=error_msg,
            )

        self.event_reporter.report_task_started(
            agent_id=self.agent_id,
            task_id=agent_input.task_id,
            workflow_id=agent_input.workflow_id,
            message=f"{self.name} started task {agent_input.task_id}.",
            dependencies=agent_input.dependencies,
        )

        try:
            raw_result = self.execute(agent_input)
            output = self.format_output(agent_input, raw_result)
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"
            logger.exception(
                "Agent %s failed on task %s", self.agent_id, agent_input.task_id
            )
            self.event_reporter.report_task_failed(
                agent_id=self.agent_id,
                task_id=agent_input.task_id,
                workflow_id=agent_input.workflow_id,
                message=f"{self.name} failed task {agent_input.task_id}.",
                error=error_msg,
                dependencies=agent_input.dependencies,
            )
            return AgentOutput(
                agent_id=self.agent_id,
                task_id=agent_input.task_id,
                workflow_id=agent_input.workflow_id,
                status="failed",
                message=f"{self.name} failed task {agent_input.task_id}.",
                error=error_msg,
            )

        if output.status == "failed":
            self.event_reporter.report_task_failed(
                agent_id=self.agent_id,
                task_id=agent_input.task_id,
                workflow_id=agent_input.workflow_id,
                message=output.message or f"{self.name} failed task {agent_input.task_id}.",
                error=output.error or "Unknown agent failure.",
                dependencies=agent_input.dependencies,
            )
        else:
            self.event_reporter.report_task_completed(
                agent_id=self.agent_id,
                task_id=agent_input.task_id,
                workflow_id=agent_input.workflow_id,
                message=output.message or f"{self.name} completed task {agent_input.task_id}.",
                dependencies=agent_input.dependencies,
            )
        return output
