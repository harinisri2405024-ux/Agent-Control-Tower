"""Unit tests for Requirement Analysis Agent using mocked NVIDIA Nemotron responses."""

from __future__ import annotations

import json
import unittest
from unittest.mock import MagicMock, patch

import httpx
from pydantic import ValidationError

from agents.common.base_agent import AgentInput, AgentOutput
from agents.common.config import AppConfig
from agents.common.event_reporter import EventReporter
from agents.common.llm import clear_shared_llm_cache
from agents.requirement_agent import (
    REQUIREMENT_ANALYSIS_SYSTEM_PROMPT,
    RequirementAnalysisAgent,
    SoftwareRequirementsSpecification,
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
            {"role": "Finance Team", "description": "Exports approved claims monthly to CSV."},
        ],
        "functional_requirements": [
            {
                "id": "FR-001",
                "title": "Expense Claim Submission",
                "description": "Authenticated employees shall submit travel expense claims with uploaded receipts.",
                "priority": "high",
                "source": "client_provided",
            },
            {
                "id": "FR-002",
                "title": "Monthly CSV Export",
                "description": "Finance users shall export approved claims to CSV on a monthly basis.",
                "priority": "medium",
                "source": "client_provided",
            },
        ],
        "non_functional_requirements": [
            {
                "id": "NFR-001",
                "category": "Security",
                "description": "Only authenticated employees shall access the portal.",
                "metric": "100% of endpoints protected by authentication",
            },
            {
                "id": "NFR-002",
                "category": "Timeliness",
                "description": "Managers shall review claims within 48 hours of submission.",
                "metric": "<= 48 hours review SLA",
            },
        ],
        "system_constraints": [
            "Approved claims must be exportable in CSV format.",
        ],
        "assumptions": [
            "Corporate SSO or employee identity provider is already available.",
        ],
        "project_risks": [
            {
                "id": "RSK-001",
                "description": "Unreadable or oversized receipt files could delay approvals.",
                "impact": "medium",
                "mitigation": "Define supported file formats and upload size limits.",
            }
        ],
        "acceptance_criteria": [
            {
                "id": "AC-001",
                "requirement_id": "FR-001",
                "criterion": "An authenticated employee can submit a claim with at least one receipt and view its status.",
            },
            {
                "id": "AC-002",
                "requirement_id": "FR-002",
                "criterion": "A finance user can download a CSV containing all approved claims for a selected month.",
            },
        ],
        "missing_or_unclear_requirements": [
            {
                "id": "GAP-001",
                "kind": "missing",
                "description": "Maximum receipt file size and supported MIME types are not specified.",
            },
            {
                "id": "GAP-002",
                "kind": "unclear",
                "description": "Escalation path when a manager misses the 48-hour approval SLA is unspecified.",
            },
        ],
        "clarification_questions": [
            "What receipt file formats and maximum upload size should be supported?",
            "What happens if a manager does not act within 48 hours?",
        ],
        "clarification_needed": True,
    }


class TestRequirementAnalysisAgent(unittest.TestCase):
    """Comprehensive unit tests for RequirementAnalysisAgent."""

    def setUp(self) -> None:
        clear_shared_llm_cache()

    def tearDown(self) -> None:
        clear_shared_llm_cache()

    def test_agent_initialization_identity_and_system_prompt(self) -> None:
        config = AppConfig(control_tower_events_enabled=False)
        with RequirementAnalysisAgent(config=config) as agent:
            self.assertEqual(agent.agent_id, "requirement_agent")
            self.assertEqual(agent.name, "Requirement Analysis Agent")
            prompt = agent.get_system_prompt()
            self.assertEqual(prompt, REQUIREMENT_ANALYSIS_SYSTEM_PROMPT)
            self.assertIn("Business Analyst", prompt)
            self.assertIn("Do NOT invent client requirements", prompt)
            self.assertIn("unique identifier", prompt)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_valid_input_generates_structured_srs_and_lifecycle_events(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        srs_payload = _sample_srs_dict()
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=json.dumps(srs_payload))
        mock_chat_nvidia.return_value = mock_llm

        emitted_events: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(202)

        config = AppConfig(
            nvidia_api_key="nvapi-mock-key",
            control_tower_events_enabled=True,
            control_tower_retry_delay_seconds=0.0,
        )

        with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
            reporter = EventReporter(config=config, client=http_client)
            with RequirementAnalysisAgent(
                config=config, event_reporter=reporter
            ) as agent:
                output = agent.run(
                    AgentInput(
                        task_id="req-task-001",
                        workflow_id="wf-enterprise-01",
                        dependencies=["client_intake"],
                        payload={
                            "project_name": "Expense Portal",
                            "project_description": (
                                "Build an expense portal for employees to submit claims with "
                                "receipts, managers to approve within 48 hours, and finance to "
                                "export monthly CSVs."
                            ),
                        },
                    )
                )

        # Shared Nemotron client was initialized once and invoked with system + user messages.
        mock_chat_nvidia.assert_called_once()
        mock_llm.invoke.assert_called_once()
        sent_messages = mock_llm.invoke.call_args[0][0]
        self.assertEqual(sent_messages[0].content, REQUIREMENT_ANALYSIS_SYSTEM_PROMPT)
        self.assertIn("Expense Portal", sent_messages[1].content)

        # AgentOutput structure and SRS sections.
        self.assertIsInstance(output, AgentOutput)
        self.assertEqual(output.status, "completed")
        self.assertEqual(output.agent_id, "requirement_agent")
        self.assertEqual(output.task_id, "req-task-001")
        self.assertEqual(output.workflow_id, "wf-enterprise-01")
        self.assertIsNone(output.error)
        self.assertIn("srs", output.result)

        srs = SoftwareRequirementsSpecification(**output.result["srs"])
        self.assertEqual(len(srs.functional_requirements), 2)
        self.assertEqual(srs.functional_requirements[0].id, "FR-001")
        self.assertEqual(len(srs.non_functional_requirements), 2)
        self.assertEqual(srs.non_functional_requirements[0].id, "NFR-001")
        self.assertEqual(len(srs.missing_or_unclear_requirements), 2)
        self.assertEqual(srs.missing_or_unclear_requirements[0].kind, "missing")
        self.assertTrue(srs.clarification_needed)
        self.assertEqual(len(srs.clarification_questions), 2)
        self.assertEqual(len(srs.acceptance_criteria), 2)

        # Lifecycle events follow exact 9-field schema and preserve metadata.
        self.assertEqual(len(emitted_events), 2)
        for event, expected_type in zip(
            emitted_events, ("task_started", "task_completed")
        ):
            self.assertEqual(set(event.keys()), EXPECTED_EVENT_FIELDS)
            self.assertEqual(event["event_type"], expected_type)
            self.assertEqual(event["agent_id"], "requirement_agent")
            self.assertEqual(event["task_id"], "req-task-001")
            self.assertEqual(event["workflow_id"], "wf-enterprise-01")
            self.assertEqual(event["dependencies"], ["client_intake"])

    def test_parses_fenced_json_with_thinking_tags(self) -> None:
        srs_json = json.dumps(_sample_srs_dict())
        wrapped_response = (
            "<think>Analyzing requirements carefully...</think>\n"
            f"```json\n{srs_json}\n```"
        )
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=wrapped_response)

        config = AppConfig(control_tower_events_enabled=False)
        agent = RequirementAnalysisAgent(config=config, llm=mock_llm)
        output = agent.run(
            {
                "task_id": "req-task-002",
                "payload": {"description": "Simple task tracker for small teams."},
            }
        )

        self.assertEqual(output.status, "completed")
        self.assertIn("srs", output.result)

    def test_invalid_input_handling(self) -> None:
        mock_llm = MagicMock()
        config = AppConfig(control_tower_events_enabled=False)
        agent = RequirementAnalysisAgent(config=config, llm=mock_llm)

        # Missing project_description
        missing_output = agent.run({"task_id": "req-bad-1", "payload": {}})
        self.assertEqual(missing_output.status, "failed")
        self.assertIn("Invalid requirement analysis payload", missing_output.error or "")

        # Blank project_description
        blank_output = agent.run(
            {"task_id": "req-bad-2", "payload": {"project_description": "   "}}
        )
        self.assertEqual(blank_output.status, "failed")
        self.assertIn("project_description must not be empty", blank_output.error or "")

        # Non-dict / non-AgentInput raw input
        bad_type_output = agent.run("not a dict")  # type: ignore[arg-type]
        self.assertEqual(bad_type_output.status, "failed")
        self.assertIn("Invalid input", bad_type_output.error or "")

        mock_llm.invoke.assert_not_called()

    def test_duplicate_requirement_ids_fail_srs_validation(self) -> None:
        bad_srs = _sample_srs_dict()
        bad_srs["functional_requirements"] = [
            {
                "id": "FR-001",
                "title": "First",
                "description": "First requirement.",
            },
            {
                "id": "FR-001",
                "title": "Duplicate",
                "description": "Duplicate ID requirement.",
            },
        ]
        with self.assertRaises(ValidationError):
            SoftwareRequirementsSpecification(**bad_srs)

    def test_malformed_llm_response_reports_task_failed(self) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Not valid JSON at all")

        emitted_events: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200)

        config = AppConfig(
            control_tower_events_enabled=True,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
            reporter = EventReporter(config=config, client=http_client)
            agent = RequirementAnalysisAgent(
                config=config, llm=mock_llm, event_reporter=reporter
            )
            output = agent.run(
                {
                    "task_id": "req-malformed",
                    "workflow_id": "wf-err",
                    "payload": {"project_description": "Build an invoicing tool."},
                }
            )

        self.assertEqual(output.status, "failed")
        self.assertIn("not valid JSON", output.error or "")
        self.assertEqual(
            [e["event_type"] for e in emitted_events],
            ["task_started", "task_failed"],
        )

    @patch("agents.common.llm.ChatNVIDIA")
    def test_model_api_failure_handled_gracefully_with_task_failed_event(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = ConnectionError("NVIDIA NIM unavailable")
        mock_chat_nvidia.return_value = mock_llm

        emitted_events: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200)

        config = AppConfig(
            nvidia_api_key="nvapi-mock-key",
            control_tower_events_enabled=True,
            control_tower_retry_delay_seconds=0.0,
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
            reporter = EventReporter(config=config, client=http_client)
            agent = RequirementAnalysisAgent(
                config=config, event_reporter=reporter
            )
            output = agent.run(
                {
                    "task_id": "req-api-fail",
                    "workflow_id": "wf-api-fail",
                    "dependencies": ["seed"],
                    "payload": {"project_description": "Build a CRM dashboard."},
                }
            )

        self.assertEqual(output.status, "failed")
        self.assertIn("LLMClientError", output.error or "")
        self.assertEqual(len(emitted_events), 2)
        self.assertEqual(emitted_events[0]["event_type"], "task_started")
        self.assertEqual(emitted_events[1]["event_type"], "task_failed")
        self.assertEqual(emitted_events[1]["dependencies"], ["seed"])
        self.assertIn("LLMClientError", emitted_events[1]["error"])


if __name__ == "__main__":
    unittest.main()
