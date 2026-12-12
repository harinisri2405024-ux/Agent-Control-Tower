"""Manual live-model verification entry point for Architecture Design Agent."""

from __future__ import annotations

import json

from agents.architecture_agent.agent import ArchitectureDesignAgent
from agents.common.config import ConfigurationError, load_config
from agents.common.llm import LLMConfig
from agents.planning_agent.schemas import ProjectPlan
from agents.requirement_agent.schemas import SoftwareRequirementsSpecification


def _main() -> int:
    try:
        base_config = load_config()
        base_config.require_nvidia_api_key()
    except ConfigurationError as exc:
        print(f"Configuration required: {exc}")
        return 1

    # Disable Control Tower HTTP calls for standalone manual verification and ensure
    # sufficient completion budget for full DB, API, and Mermaid diagram JSON.
    manual_config = base_config.model_copy(
        update={"control_tower_events_enabled": False}
    )
    llm_config = LLMConfig(max_completion_tokens=max(base_config.nvidia_max_tokens, 4096))

    sample_srs = SoftwareRequirementsSpecification(
        project_summary=(
            "Internal Expense Approval Portal enabling employees to submit travel "
            "expense claims with receipts, managers to review within 48 hours, and "
            "finance to export approved claims monthly to CSV."
        ),
        project_objectives=[
            "Allow authenticated employees to submit expense claims with receipts.",
            "Support manager review within a 48-hour SLA.",
            "Enable monthly CSV export for finance.",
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
                "title": "Manager Approval Workflow",
                "description": "Managers approve or reject claims within 48 hours.",
                "priority": "high",
            },
            {
                "id": "FR-003",
                "title": "Monthly CSV Export",
                "description": "Finance exports approved claims monthly as CSV.",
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

    sample_plan = ProjectPlan(
        project_summary="Delivery plan for the Internal Expense Approval Portal.",
        tasks=[
            {
                "id": "TASK-001",
                "title": "Authentication & SSO Setup",
                "description": "Configure enterprise SSO authentication and RBAC.",
                "priority": "critical",
                "estimated_duration": "3 days (estimated)",
                "requirement_ids": ["NFR-001"],
            },
            {
                "id": "TASK-002",
                "title": "Expense Claim Submission",
                "description": "Build claim submission endpoint and receipt storage.",
                "priority": "high",
                "estimated_duration": "4 days (estimated)",
                "requirement_ids": ["FR-001", "AC-001"],
            },
            {
                "id": "TASK-003",
                "title": "Manager Review & Monthly CSV Export",
                "description": "Implement approval workflow, 48h SLA tracking, and CSV export.",
                "priority": "high",
                "estimated_duration": "5 days (estimated)",
                "requirement_ids": ["FR-002", "FR-003"],
            },
        ],
        dependencies=[
            {"task_id": "TASK-002", "depends_on_task_id": "TASK-001"},
            {"task_id": "TASK-003", "depends_on_task_id": "TASK-002"},
        ],
        milestones=[
            {
                "id": "MS-001",
                "name": "Portal MVP Complete",
                "task_ids": ["TASK-001", "TASK-002", "TASK-003"],
                "expected_completion_point": "After TASK-003 (estimate)",
            }
        ],
        resource_suggestions=[
            {
                "role": "Backend Engineer",
                "required_skills": ["Python", "REST APIs", "SQL"],
                "suggested_allocation": "1 FTE (assumed)",
                "assigned_task_ids": ["TASK-001", "TASK-002", "TASK-003"],
            }
        ],
        estimated_timeline={
            "total_estimated_duration": "12 days (estimated)",
            "is_estimate": True,
            "estimation_assumptions": ["Assumes sequential task execution."],
        },
        planning_risks=[
            {
                "id": "PRSK-001",
                "description": "SSO integration delay.",
                "impact": "high",
                "mitigation": "Confirm SSO metadata early.",
            }
        ],
        assumptions=["Team headcount is not specified in the SRS."],
    )

    sample_input = {
        "task_id": "manual-arch-001",
        "workflow_id": "manual-wf-001",
        "dependencies": ["requirement_agent", "planning_agent"],
        "payload": {
            "srs": sample_srs.model_dump(mode="json"),
            "project_plan": sample_plan.model_dump(mode="json"),
        },
    }

    with ArchitectureDesignAgent(config=manual_config, llm_config=llm_config) as agent:
        output = agent.run(sample_input)

    print(f"Status: {output.status}")
    if output.error:
        print(f"Error: {output.error}")
        return 1
    print(json.dumps(output.result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
