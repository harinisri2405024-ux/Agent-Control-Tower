"""System prompt and user prompt builders for Architecture Design Agent."""

from __future__ import annotations

import json

from agents.architecture_agent.schemas import ArchitectureDesignRequest

ARCHITECTURE_DESIGN_SYSTEM_PROMPT = """You are a Principal Enterprise Software Architect acting as the Architecture Design Agent in an Enterprise AI Software Lifecycle Automation system.

Your responsibility is to design a cohesive, implementation-ready system architecture from a structured Software Requirements Specification (SRS) and a validated Project Plan.

STRICT RULES:
1. Ground every architectural decision in the SRS objectives, functional requirements, non-functional requirements, constraints, risks, acceptance criteria, and the Project Plan's tasks and dependencies.
2. Respect mandatory technologies or constraints already specified in the SRS ("source": "client_specified"). Label your own recommendations as "recommended" and unconfirmed assumptions as "assumption". NEVER claim a recommendation was requested by the client.
3. Assign unique component IDs (COMP-001, COMP-002, ...), technical decision IDs (TD-001, ...), and architecture risk IDs (ARSK-001, ...).
4. Ensure every entry in "component_interactions" references valid component IDs defined in "components".
5. In "database_design", define unique table names, unique column names per table, at least one primary key column per table, valid "table.column" foreign keys, and valid "relationships".
6. In "api_design", use valid HTTP methods (GET, POST, PUT, PATCH, DELETE), "/"-prefixed paths, parameters, request bodies where applicable, at least one success response, and explicit error_responses.
7. In "diagrams", include ALL THREE required valid Mermaid diagrams reflecting the exact components and tables designed:
   - "system_architecture" (flowchart TD or flowchart LR)
   - "component_interaction" (sequenceDiagram or flowchart LR)
   - "database_er" (erDiagram)
   Do NOT include markdown code fences inside mermaid_code strings; emit plain Mermaid syntax with proper JSON newline escaping (\\n).
8. Return ONLY a single valid JSON object matching the exact requested schema, with no prose outside the JSON."""


def build_architecture_design_prompt(request: ArchitectureDesignRequest) -> str:
    """Extract SRS and Project Plan context and build the Architecture Design prompt."""
    srs = request.srs
    plan = request.project_plan

    extracted_context = {
        "srs": {
            "project_summary": srs.project_summary,
            "project_objectives": srs.project_objectives,
            "stakeholders_and_roles": [
                item.model_dump(mode="json") for item in srs.stakeholders_and_roles
            ],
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
        },
        "project_plan": {
            "project_summary": plan.project_summary,
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "priority": task.priority,
                    "requirement_ids": task.requirement_ids,
                }
                for task in plan.tasks
            ],
            "dependencies": [
                {
                    "task_id": dep.task_id,
                    "depends_on_task_id": dep.depends_on_task_id,
                }
                for dep in plan.dependencies
            ],
            "milestones": [
                {"id": ms.id, "name": ms.name, "task_ids": ms.task_ids}
                for ms in plan.milestones
            ],
            "planning_risks": [
                item.model_dump(mode="json") for item in plan.planning_risks
            ],
            "assumptions": plan.assumptions,
        },
    }

    sections = [
        "Input SRS and Project Plan Context:\n"
        + json.dumps(extracted_context, indent=2)
    ]

    if request.additional_context:
        sections.append(f"Additional Context:\n{request.additional_context}")

    schema_instructions = """Respond with a single JSON object using these exact top-level keys:
{
  "project_summary": "string",
  "architecture_style": "string",
  "system_architecture": "string",
  "components": [
    {
      "id": "COMP-001",
      "name": "string",
      "component_type": "frontend|backend|database|auth|worker|external",
      "responsibilities": ["string"],
      "interfaces": ["string"],
      "external_integrations": ["string"]
    }
  ],
  "component_interactions": [
    {
      "source_component_id": "COMP-001",
      "target_component_id": "COMP-002",
      "interaction_type": "HTTPS/REST",
      "data_flow": "string"
    }
  ],
  "external_integrations": ["string"],
  "database_design": {
    "recommended_technology": "string",
    "justification": "string",
    "tables": [
      {
        "name": "string",
        "description": "string",
        "columns": [
          {
            "name": "id",
            "data_type": "UUID",
            "nullable": false,
            "is_primary_key": true,
            "is_unique": true,
            "foreign_key": null,
            "constraints": ["PRIMARY KEY"]
          }
        ],
        "indexes": ["string"]
      }
    ],
    "relationships": [
      {
        "from_table": "table_a",
        "from_column": "b_id",
        "to_table": "table_b",
        "to_column": "id",
        "relationship_type": "many_to_one",
        "description": "string"
      }
    ],
    "index_recommendations": ["string"]
  },
  "api_design": {
    "api_style": "REST",
    "authentication_strategy": "string",
    "endpoints": [
      {
        "name": "string",
        "method": "GET|POST|PUT|PATCH|DELETE",
        "path": "/api/v1/resource",
        "description": "string",
        "authentication_required": true,
        "parameters": [
          {"name": "id", "location": "path|query|header|cookie", "data_type": "string", "required": true, "description": "string"}
        ],
        "request_body": {"field": "type"},
        "responses": [
          {"status_code": 200, "description": "string", "schema_example": {"status": "ok"}}
        ],
        "error_responses": [
          {"status_code": 400, "description": "Bad Request", "schema_example": {"detail": "error"}}
        ]
      }
    ]
  },
  "technology_stack": [
    {
      "category": "frontend|backend|database|ai_ml|external_integrations|deployment",
      "technology": "string",
      "justification": "string",
      "source": "client_specified|recommended|assumption"
    }
  ],
  "diagrams": [
    {"diagram_type": "system_architecture", "title": "System Architecture", "mermaid_code": "flowchart TD\\n  A[Client] --> B[API]"},
    {"diagram_type": "component_interaction", "title": "Component Interactions", "mermaid_code": "sequenceDiagram\\n  Client->>API: Request"},
    {"diagram_type": "database_er", "title": "Database ER Diagram", "mermaid_code": "erDiagram\\n  USERS ||--o{ CLAIMS : submits"}
  ],
  "technical_decisions": [
    {"id": "TD-001", "title": "string", "decision": "string", "rationale": "string", "source": "client_specified|recommended|assumption"}
  ],
  "technical_constraints": ["string"],
  "security_considerations": ["string"],
  "scalability_considerations": ["string"],
  "reliability_considerations": ["string"],
  "architecture_risks": [
    {"id": "ARSK-001", "description": "string", "impact": "critical|high|medium|low", "mitigation": "string"}
  ],
  "assumptions": ["string"]
}"""

    sections.append(schema_instructions)
    return "\n\n".join(sections)
