"""Unit tests for Project Planning Agent using mocked NVIDIA Nemotron responses."""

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
from agents.planning_agent import (
    PROJECT_PLANNING_SYSTEM_PROMPT,
    ProjectPlan,
    ProjectPlanningAgent,
)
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


def _sample_srs() -> SoftwareRequirementsSpecification:
    return SoftwareRequirementsSpecification(
        project_summary=(
            "Internal Expense Approval Portal enabling employees to submit travel "
            "expense claims with receipts, managers to approve within 48 hours, and "
            "finance to export approved claims monthly to CSV."
        ),
        project_objectives=[
            "Digitize employee travel expense claims.",
            "Enforce 48-hour manager review SLA.",
            "Support monthly CSV exports for finance.",
        ],
        functional_requirements=[
            {
                "id": "FR-001",
                "title": "Expense Claim Submission",
                "description": "Authenticated employees submit claims with receipts.",
                "priority": "high",
            },
            {
                "id": "FR-002",
                "title": "Manager Claim Review",
                "description": "Managers approve or reject claims within 48 hours.",
                "priority": "high",
            },
            {
                "id": "FR-003",
                "title": "Monthly CSV Export",
                "description": "Finance exports approved claims monthly to CSV.",
                "priority": "medium",
            },
        ],
        non_functional_requirements=[
            {
                "id": "NFR-001",
                "category": "Security",
                "description": "Restrict portal access to authenticated employees.",
                "metric": "100% authenticated endpoints",
            }
        ],
        system_constraints=["Must be delivered as a web portal."],
        assumptions=["Enterprise SSO is available for authentication."],
        project_risks=[
            {
                "id": "RSK-001",
                "description": "SSO integration complexity may delay authentication.",
                "impact": "high",
                "mitigation": "Validate SSO metadata early.",
            }
        ],
        acceptance_criteria=[
            {
                "id": "AC-001",
                "requirement_id": "FR-001",
                "criterion": "Authenticated employee submits a claim with a receipt.",
            }
        ],
    )


def _sample_plan_dict() -> dict[str, object]:
    return {
        "project_summary": "Phased delivery plan for the Internal Expense Approval Portal.",
        "tasks": [
            {
                "id": "TASK-001",
                "title": "Authentication & SSO Integration",
                "description": "Configure enterprise authentication and role guards.",
                "priority": "critical",
                "subtasks": [
                    {
                        "id": "SUB-001",
                        "title": "Integrate SSO provider",
                        "description": "Verify OIDC/SAML claims mapping.",
                    }
                ],
                "estimated_duration": "3 days (estimated)",
                "estimated_effort_hours": 24.0,
                "requirement_ids": ["NFR-001"],
            },
            {
                "id": "TASK-002",
                "title": "Expense Claim Submission API & UI",
                "description": "Implement claim creation and receipt upload.",
                "priority": "high",
                "subtasks": [
                    {
                        "id": "SUB-001",
                        "title": "Build receipt upload handler",
                        "description": "Validate receipt payload and storage.",
                    }
                ],
                "estimated_duration": "4 days (estimated)",
                "estimated_effort_hours": 32.0,
                "requirement_ids": ["FR-001"],
            },
            {
                "id": "TASK-003",
                "title": "Manager Approval Workflow & CSV Export",
                "description": "Build 48-hour SLA tracking, decisions, and monthly CSV export.",
                "priority": "medium",
                "subtasks": [],
                "estimated_duration": "4 days (estimated)",
                "estimated_effort_hours": 32.0,
                "requirement_ids": ["FR-002", "FR-003"],
            },
        ],
        "dependencies": [
            {
                "task_id": "TASK-002",
                "depends_on_task_id": "TASK-001",
                "dependency_type": "finish_to_start",
                "rationale": "Claims require authenticated employee identity.",
            },
            {
                "task_id": "TASK-003",
                "depends_on_task_id": "TASK-002",
                "dependency_type": "finish_to_start",
                "rationale": "Approval and export operate on submitted claims.",
            },
        ],
        "milestones": [
            {
                "id": "MS-001",
                "name": "Core Auth & Claim Intake Ready",
                "description": "Authentication and submission flow functional.",
                "task_ids": ["TASK-001", "TASK-002"],
                "expected_completion_point": "After Week 1-2 (estimate)",
            },
            {
                "id": "MS-002",
                "name": "Approval & Finance Export Ready",
                "description": "End-to-end expense lifecycle complete.",
                "task_ids": ["TASK-003"],
                "expected_completion_point": "After Week 3 (estimate)",
            },
        ],
        "resource_suggestions": [
            {
                "role": "Backend Engineer",
                "required_skills": ["Python", "API design", "Authentication"],
                "suggested_allocation": "1 FTE (assumed)",
                "assigned_task_ids": ["TASK-001", "TASK-002", "TASK-003"],
            },
            {
                "role": "Frontend Engineer",
                "required_skills": ["React", "Form validation"],
                "suggested_allocation": "1 FTE (assumed)",
                "assigned_task_ids": ["TASK-002", "TASK-003"],
            },
        ],
        "estimated_timeline": {
            "total_estimated_duration": "2-3 weeks (estimated; excludes external SSO provisioning delays)",
            "is_estimate": True,
            "estimation_assumptions": [
                "Assumes sequential backend/frontend handoff across 11 estimated work days.",
                "Team availability and exact start dates are not specified in the SRS.",
            ],
        },
        "planning_risks": [
            {
                "id": "PRSK-001",
                "description": "Enterprise SSO metadata availability could delay TASK-001.",
                "potential_delay": "2-4 days (estimated)",
                "impact": "high",
                "mitigation": "Confirm SSO configuration details before sprint start.",
            }
        ],
        "assumptions": [
            "Estimates assume a small dedicated team since headcount is unspecified in the SRS."
        ],
    }


class TestProjectPlanningAgent(unittest.TestCase):
    """Automated unit tests for ProjectPlanningAgent."""

    def setUp(self) -> None:
        clear_shared_llm_cache()

    def tearDown(self) -> None:
        clear_shared_llm_cache()

    def test_agent_initialization_identity_and_prompt(self) -> None:
        config = AppConfig(control_tower_events_enabled=False)
        with ProjectPlanningAgent(config=config) as agent:
            self.assertEqual(agent.agent_id, "planning_agent")
            self.assertEqual(agent.name, "Project Planning Agent")
            prompt = agent.get_system_prompt()
            self.assertEqual(prompt, PROJECT_PLANNING_SYSTEM_PROMPT)
            self.assertIn("Project Planning Agent", prompt)
            self.assertIn("circular dependencies", prompt)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_valid_srs_model_input_generates_plan_and_lifecycle_events(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        plan_dict = _sample_plan_dict()
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=json.dumps(plan_dict))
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
        srs = _sample_srs()

        with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
            reporter = EventReporter(config=config, client=http_client)
            with ProjectPlanningAgent(
                config=config, event_reporter=reporter
            ) as agent:
                output = agent.run(
                    AgentInput(
                        task_id="plan-task-001",
                        workflow_id="wf-enterprise-01",
                        dependencies=["requirement_agent"],
                        payload={"srs": srs},
                    )
                )

        mock_chat_nvidia.assert_called_once()
        mock_llm.invoke.assert_called_once()
        sent_messages = mock_llm.invoke.call_args[0][0]
        self.assertEqual(sent_messages[0].content, PROJECT_PLANNING_SYSTEM_PROMPT)
        self.assertIn("FR-001", sent_messages[1].content)
        self.assertIn("NFR-001", sent_messages[1].content)
        self.assertIn("AC-001", sent_messages[1].content)

        self.assertIsInstance(output, AgentOutput)
        self.assertEqual(output.status, "completed")
        self.assertEqual(output.agent_id, "planning_agent")
        self.assertEqual(output.task_id, "plan-task-001")
        self.assertEqual(output.workflow_id, "wf-enterprise-01")
        self.assertIsNone(output.error)
        self.assertIn("project_plan", output.result)

        plan = ProjectPlan(**output.result["project_plan"])
        self.assertEqual(len(plan.tasks), 3)
        self.assertEqual(plan.tasks[0].priority, "critical")
        self.assertEqual(len(plan.dependencies), 2)
        self.assertEqual(len(plan.milestones), 2)
        self.assertEqual(len(plan.resource_suggestions), 2)
        self.assertTrue(plan.estimated_timeline.is_estimate)
        self.assertEqual(len(plan.planning_risks), 1)
        self.assertEqual(len(plan.assumptions), 1)

        self.assertEqual(len(emitted_events), 2)
        for event, expected_type in zip(
            emitted_events, ("task_started", "task_completed")
        ):
            self.assertEqual(set(event.keys()), EXPECTED_EVENT_FIELDS)
            self.assertEqual(event["event_type"], expected_type)
            self.assertEqual(event["agent_id"], "planning_agent")
            self.assertEqual(event["task_id"], "plan-task-001")
            self.assertEqual(event["workflow_id"], "wf-enterprise-01")
            self.assertEqual(event["dependencies"], ["requirement_agent"])

    def test_accepts_direct_srs_dict_and_fenced_thinking_response(self) -> None:
        plan_json = json.dumps(_sample_plan_dict())
        wrapped = f"<think>Structuring tasks...</think>\n```json\n{plan_json}\n```"
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=wrapped)

        config = AppConfig(control_tower_events_enabled=False)
        srs_dict = _sample_srs().model_dump(mode="json")
        with ProjectPlanningAgent(config=config, llm=mock_llm) as agent:
            output = agent.run({"task_id": "plan-direct", "payload": srs_dict})

        self.assertEqual(output.status, "completed")
        self.assertIn("project_plan", output.result)

    def test_invalid_input_handling(self) -> None:
        mock_llm = MagicMock()
        config = AppConfig(control_tower_events_enabled=False)
        with ProjectPlanningAgent(config=config, llm=mock_llm) as agent:
            empty_output = agent.run({"task_id": "plan-bad-1", "payload": {}})
            self.assertEqual(empty_output.status, "failed")
            self.assertIn("Invalid project planning payload", empty_output.error or "")

            bad_srs_output = agent.run(
                {
                    "task_id": "plan-bad-2",
                    "payload": {"srs": {"project_summary": "   "}},
                }
            )
            self.assertEqual(bad_srs_output.status, "failed")
            self.assertIn("Invalid project planning payload", bad_srs_output.error or "")

            bad_type_output = agent.run(12345)  # type: ignore[arg-type]
            self.assertEqual(bad_type_output.status, "failed")
            self.assertIn("Invalid input", bad_type_output.error or "")

        mock_llm.invoke.assert_not_called()

    def test_missing_or_malformed_llm_output_reports_task_failed(self) -> None:
        emitted_events: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200)

        for raw_reply in ("", "not-json-output", json.dumps({"project_summary": "only"})):
            emitted_events.clear()
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = MagicMock(content=raw_reply)
            config = AppConfig(
                control_tower_events_enabled=True,
                control_tower_retry_delay_seconds=0.0,
            )
            with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
                reporter = EventReporter(config=config, client=http_client)
                with ProjectPlanningAgent(
                    config=config, llm=mock_llm, event_reporter=reporter
                ) as agent:
                    output = agent.run(
                        {
                            "task_id": "plan-malformed",
                            "workflow_id": "wf-err",
                            "payload": {"srs": _sample_srs()},
                        }
                    )

            self.assertEqual(output.status, "failed")
            self.assertEqual(
                [e["event_type"] for e in emitted_events],
                ["task_started", "task_failed"],
            )

    def test_rejects_duplicate_task_ids(self) -> None:
        bad_plan = _sample_plan_dict()
        tasks = list(bad_plan["tasks"])  # type: ignore[arg-type]
        tasks[1] = dict(tasks[1], id="TASK-001")
        bad_plan["tasks"] = tasks

        with self.assertRaises(ValidationError) as ctx:
            ProjectPlan(**bad_plan)
        self.assertIn("Duplicate task identifier", str(ctx.exception))

    def test_rejects_invalid_dependency_references(self) -> None:
        bad_plan = _sample_plan_dict()
        bad_plan["dependencies"] = [
            {
                "task_id": "TASK-002",
                "depends_on_task_id": "TASK-999",
                "dependency_type": "finish_to_start",
            }
        ]
        with self.assertRaises(ValidationError) as ctx:
            ProjectPlan(**bad_plan)
        self.assertIn("unknown prerequisite task", str(ctx.exception))

        bad_milestone_plan = _sample_plan_dict()
        milestones = list(bad_milestone_plan["milestones"])  # type: ignore[arg-type]
        milestones[0] = dict(milestones[0], task_ids=["TASK-UNKNOWN"])
        bad_milestone_plan["milestones"] = milestones
        with self.assertRaises(ValidationError) as ms_ctx:
            ProjectPlan(**bad_milestone_plan)
        self.assertIn("unknown task", str(ms_ctx.exception))

    def test_rejects_self_dependency(self) -> None:
        bad_plan = _sample_plan_dict()
        bad_plan["dependencies"] = [
            {
                "task_id": "TASK-001",
                "depends_on_task_id": "TASK-001",
                "dependency_type": "finish_to_start",
            }
        ]
        with self.assertRaises(ValidationError) as ctx:
            ProjectPlan(**bad_plan)
        self.assertIn("Self-dependency is not allowed", str(ctx.exception))

    def test_rejects_circular_dependencies(self) -> None:
        # 2-node cycle: TASK-001 <-> TASK-002
        two_node_cycle = _sample_plan_dict()
        two_node_cycle["dependencies"] = [
            {"task_id": "TASK-001", "depends_on_task_id": "TASK-002"},
            {"task_id": "TASK-002", "depends_on_task_id": "TASK-001"},
        ]
        with self.assertRaises(ValidationError) as ctx_2:
            ProjectPlan(**two_node_cycle)
        self.assertIn("Circular dependency detected", str(ctx_2.exception))

        # 3-node cycle: TASK-001 -> TASK-002 -> TASK-003 -> TASK-001
        three_node_cycle = _sample_plan_dict()
        three_node_cycle["dependencies"] = [
            {"task_id": "TASK-001", "depends_on_task_id": "TASK-002"},
            {"task_id": "TASK-002", "depends_on_task_id": "TASK-003"},
            {"task_id": "TASK-003", "depends_on_task_id": "TASK-001"},
        ]
        with self.assertRaises(ValidationError) as ctx_3:
            ProjectPlan(**three_node_cycle)
        self.assertIn("Circular dependency detected", str(ctx_3.exception))


if __name__ == "__main__":
    unittest.main()
