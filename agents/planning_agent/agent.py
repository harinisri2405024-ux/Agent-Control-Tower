"""Project Planning Agent implementation using the shared NVIDIA Nemotron model."""

from __future__ import annotations

import json
import re
from typing import Any, Optional, Sequence

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from agents.common.base_agent import AgentInput, AgentOutput, BaseAgent
from agents.common.config import AppConfig
from agents.common.event_reporter import EventReporter
from agents.common.llm import LLMConfig, invoke_llm
from agents.planning_agent.prompts import (
    PROJECT_PLANNING_SYSTEM_PROMPT,
    build_project_planning_prompt,
)
from agents.planning_agent.schemas import ProjectPlan, ProjectPlanningRequest

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def _extract_json_text(raw_text: str) -> str:
    """Strip reasoning tags or markdown fences and extract a JSON object string."""
    cleaned = _THINK_BLOCK_RE.sub("", raw_text).strip()
    fence_match = _CODE_FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    if cleaned.startswith("{") and cleaned.endswith("}"):
        return cleaned

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


class ProjectPlanningAgent(BaseAgent):
    """Specialized agent that turns a structured SRS into a dependency-validated project plan."""

    DEFAULT_AGENT_ID = "planning_agent"
    DEFAULT_NAME = "Project Planning Agent"
    DEFAULT_DESCRIPTION = (
        "Transforms a structured Software Requirements Specification (SRS) into "
        "tasks, priorities, dependencies, milestones, resource suggestions, "
        "timeline estimates, and planning risks."
    )

    def __init__(
        self,
        *,
        agent_id: str = DEFAULT_AGENT_ID,
        name: str = DEFAULT_NAME,
        description: str = DEFAULT_DESCRIPTION,
        system_prompt: str = PROJECT_PLANNING_SYSTEM_PROMPT,
        tools: Optional[Sequence[Any]] = None,
        config: Optional[AppConfig] = None,
        llm_config: Optional[LLMConfig] = None,
        llm: Optional[Any] = None,
        event_reporter: Optional[EventReporter] = None,
    ) -> None:
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            system_prompt=system_prompt,
            tools=tools,
            config=config,
            llm_config=llm_config,
            llm=llm,
            event_reporter=event_reporter,
        )

    def parse_request(self, agent_input: AgentInput) -> ProjectPlanningRequest:
        """Validate AgentInput.payload as a ProjectPlanningRequest containing an SRS."""
        try:
            return ProjectPlanningRequest(**agent_input.payload)
        except ValidationError as exc:
            raise ValueError(f"Invalid project planning payload: {exc}") from exc

    def parse_plan_response(self, raw_content: Any) -> ProjectPlan:
        """Parse and validate LLM output into a ProjectPlan."""
        if isinstance(raw_content, ProjectPlan):
            return raw_content
        if isinstance(raw_content, dict):
            try:
                return ProjectPlan(**raw_content)
            except ValidationError as exc:
                raise ValueError(f"Invalid project plan structure from model: {exc}") from exc
        if not isinstance(raw_content, str) or not raw_content.strip():
            raise ValueError("Model returned an empty or unsupported project plan response.")

        json_text = _extract_json_text(raw_content)
        try:
            parsed = json.loads(json_text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Model response was not valid JSON: {exc}") from exc

        if not isinstance(parsed, dict):
            raise ValueError("Model project plan JSON root must be an object.")

        try:
            return ProjectPlan(**parsed)
        except ValidationError as exc:
            raise ValueError(f"Invalid project plan structure from model: {exc}") from exc

    def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Generate a validated project plan from an SRS using the shared Nemotron model."""
        request = self.parse_request(agent_input)
        llm = self.get_llm()

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=build_project_planning_prompt(request)),
        ]
        response = invoke_llm(llm, messages)
        metadata = getattr(response, "response_metadata", None)
        if isinstance(metadata, dict) and metadata.get("finish_reason") == "length":
            raise ValueError(
                "Model response was truncated because max_tokens limit was reached; "
                "increase NVIDIA_MAX_TOKENS to generate the full project plan."
            )
        raw_content = getattr(response, "content", response)
        plan = self.parse_plan_response(raw_content)

        return AgentOutput(
            agent_id=self.agent_id,
            task_id=agent_input.task_id,
            workflow_id=agent_input.workflow_id,
            status="completed",
            result={"project_plan": plan.model_dump(mode="json")},
            message=f"{self.name} completed project plan generation for task {agent_input.task_id}.",
        )
