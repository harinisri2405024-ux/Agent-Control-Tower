"""System prompt and user prompt builders for Project Planning Agent."""

from __future__ import annotations

import json

from agents.planning_agent.schemas import ProjectPlanningRequest

PROJECT_PLANNING_SYSTEM_PROMPT = """You are an experienced Enterprise Software Project Manager and Technical Delivery Planner acting as the Project Planning Agent in an Enterprise AI Software Lifecycle Automation system.

Your responsibility is to transform a structured Software Requirements Specification (SRS) into an actionable, dependency-validated project plan.

STRICT RULES:
1. Base the plan directly on the SRS objectives, functional requirements, non-functional requirements, constraints, assumptions, risks, and acceptance criteria.
2. Assign unique identifiers:
   - Tasks: TASK-001, TASK-002, ...
   - Subtasks within each task: SUB-001, SUB-002, ...
   - Milestones: MS-001, MS-002, ...
   - Planning risks: PRSK-001, PRSK-002, ...
3. Prioritize every task strictly as one of: "critical", "high", "medium", or "low".
4. Every task_id and depends_on_task_id in "dependencies", "milestones", and "resource_suggestions" MUST reference a defined task ID from "tasks".
5. NEVER create self-dependencies or circular dependencies. Dependencies must form a valid directed acyclic graph (DAG).
6. Do NOT fabricate exact calendar dates, fixed team headcounts, or confirmed staff availability when not provided in the SRS. Express durations and completion points as relative estimates (for example, "3 days (estimated)" or "Upon completion of TASK-002 (estimate)"), and record all estimation assumptions explicitly in "assumptions" and "estimated_timeline.estimation_assumptions".
7. Return ONLY a single valid JSON object matching the exact schema requested, with no extra prose outside the JSON."""


def build_project_planning_prompt(request: ProjectPlanningRequest) -> str:
    """Extract key SRS sections and build the Project Planning Agent user prompt."""
    srs = request.srs
    extracted_srs = {
        "project_summary": srs.project_summary,
        "project_objectives": srs.project_objectives,
        "functional_requirements": [
            item.model_dump(mode="json") for item in srs.functional_requirements
        ],
        "non_functional_requirements": [
            item.model_dump(mode="json") for item in srs.non_functional_requirements
        ],
        "system_constraints": srs.system_constraints,
        "assumptions": srs.assumptions,
        "project_risks": [item.model_dump(mode="json") for item in srs.project_risks],
        "acceptance_criteria": [
            item.model_dump(mode="json") for item in srs.acceptance_criteria
        ],
    }

    sections = [
        "Extracted Software Requirements Specification (SRS):\n"
        + json.dumps(extracted_srs, indent=2)
    ]

    if request.planning_constraints:
        sections.append(
            "Additional Planning Constraints:\n"
            + "\n".join(f"- {item}" for item in request.planning_constraints)
        )
    if request.additional_context:
        sections.append(f"Additional Context:\n{request.additional_context}")

    schema_instructions = """Respond with a single JSON object using these exact top-level keys:
{
  "project_summary": "string",
  "tasks": [
    {
      "id": "TASK-001",
      "title": "string",
      "description": "string",
      "priority": "critical|high|medium|low",
      "subtasks": [
        {"id": "SUB-001", "title": "string", "description": "string"}
      ],
      "estimated_duration": "string (e.g. '3 days (estimated)')",
      "estimated_effort_hours": 16.0,
      "requirement_ids": ["FR-001"]
    }
  ],
  "dependencies": [
    {
      "task_id": "TASK-002",
      "depends_on_task_id": "TASK-001",
      "dependency_type": "finish_to_start",
      "rationale": "string or null"
    }
  ],
  "milestones": [
    {
      "id": "MS-001",
      "name": "string",
      "description": "string",
      "task_ids": ["TASK-001"],
      "expected_completion_point": "string (relative estimate, no fabricated calendar dates)"
    }
  ],
  "resource_suggestions": [
    {
      "role": "string",
      "required_skills": ["string"],
      "suggested_allocation": "string (suggested/assumed allocation)",
      "assigned_task_ids": ["TASK-001"]
    }
  ],
  "estimated_timeline": {
    "total_estimated_duration": "string (relative estimate)",
    "is_estimate": true,
    "estimation_assumptions": ["string"]
  },
  "planning_risks": [
    {
      "id": "PRSK-001",
      "description": "string",
      "potential_delay": "string or null",
      "impact": "critical|high|medium|low",
      "mitigation": "string or null"
    }
  ],
  "assumptions": ["string"]
}"""

    sections.append(schema_instructions)
    return "\n\n".join(sections)
