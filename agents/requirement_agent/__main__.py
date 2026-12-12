"""Manual live-model verification entry point for Requirement Analysis Agent."""

from __future__ import annotations

import json

from agents.common.config import ConfigurationError, load_config
from agents.requirement_agent.agent import RequirementAnalysisAgent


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

    sample_input = {
        "task_id": "manual-req-001",
        "workflow_id": "manual-wf-001",
        "payload": {
            "project_name": "Internal Expense Approval Portal",
            "project_description": (
                "Build a web portal where employees submit travel expense claims with "
                "receipts, managers approve or reject claims within 48 hours, and finance "
                "exports approved claims monthly to CSV. Only authenticated employees may "
                "access the portal."
            ),
        },
    }

    with RequirementAnalysisAgent(config=manual_config) as agent:
        output = agent.run(sample_input)

    print(f"Status: {output.status}")
    if output.error:
        print(f"Error: {output.error}")
        return 1
    print(json.dumps(output.result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
