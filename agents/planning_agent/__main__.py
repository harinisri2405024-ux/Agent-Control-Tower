"""Manual live-model verification entry point for Project Planning Agent."""

from __future__ import annotations

import json

from agents.common.config import ConfigurationError, load_config
from agents.planning_agent.agent import ProjectPlanningAgent
from agents.requirement_agent.schemas import SoftwareRequirementsSpecification


def _main() -> int:
    try:
        base_config = load_config()
        base_config.require_nvidia_api_key()
    except ConfigurationError as exc:
        print(f"Configuration required: {exc}")
        return 1

    # Disable Control Tower HTTP calls for standalone manual agent verification
    # while preserving loaded NVIDIA Nemotron credentials and model settings.
    manual_config = base_config.model_copy(
        update={"control_tower_events_enabled": False}
    )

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
                "description": "Authenticated employees submit travel claims with receipts.",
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
        assumptions=["Enterprise identity provider is available for authentication."],
        project_risks=[
            {
                "id": "RSK-001",
                "description": "SSO integration complexity could delay authentication.",
                "impact": "high",
                "mitigation": "Validate SSO contract early.",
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

    sample_input = {
        "task_id": "manual-plan-001",
        "workflow_id": "manual-wf-001",
        "dependencies": ["requirement_agent"],
        "payload": {"srs": sample_srs.model_dump(mode="json")},
    }

    with ProjectPlanningAgent(config=manual_config) as agent:
        output = agent.run(sample_input)

    print(f"Status: {output.status}")
    if output.error:
        print(f"Error: {output.error}")
        return 1
    print(json.dumps(output.result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
