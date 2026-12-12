"""Unit tests for Architecture Design Agent using mocked NVIDIA Nemotron responses."""

from __future__ import annotations

import copy
import json
import unittest
from unittest.mock import MagicMock, patch

import httpx
from pydantic import ValidationError

from agents.architecture_agent import (
    ARCHITECTURE_DESIGN_SYSTEM_PROMPT,
    ArchitectureDesign,
    ArchitectureDesignAgent,
)
from agents.common.base_agent import AgentInput, AgentOutput
from agents.common.config import AppConfig
from agents.common.event_reporter import EventReporter
from agents.common.llm import clear_shared_llm_cache
from agents.planning_agent.schemas import ProjectPlan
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
            "Allow authenticated employees to submit travel expense claims.",
            "Support manager review within a 48-hour SLA.",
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
        assumptions=["Enterprise SSO is available."],
    )


def _sample_plan() -> ProjectPlan:
    return ProjectPlan(
        project_summary="Delivery plan for Internal Expense Approval Portal.",
        tasks=[
            {
                "id": "TASK-001",
                "title": "SSO & Auth Integration",
                "description": "Configure enterprise SSO and role guards.",
                "priority": "critical",
                "estimated_duration": "3 days (estimated)",
                "requirement_ids": ["NFR-001"],
            },
            {
                "id": "TASK-002",
                "title": "Claim Submission & Review APIs",
                "description": "Implement expense submission and manager approval APIs.",
                "priority": "high",
                "estimated_duration": "5 days (estimated)",
                "requirement_ids": ["FR-001", "FR-002"],
            },
        ],
        dependencies=[
            {"task_id": "TASK-002", "depends_on_task_id": "TASK-001"},
        ],
        milestones=[
            {
                "id": "MS-001",
                "name": "Core Portal API Ready",
                "task_ids": ["TASK-001", "TASK-002"],
                "expected_completion_point": "After TASK-002 (estimate)",
            }
        ],
        resource_suggestions=[
            {
                "role": "Backend Engineer",
                "required_skills": ["Python", "FastAPI", "PostgreSQL"],
                "suggested_allocation": "1 FTE (assumed)",
                "assigned_task_ids": ["TASK-001", "TASK-002"],
            }
        ],
        estimated_timeline={
            "total_estimated_duration": "8 days (estimated)",
            "is_estimate": True,
            "estimation_assumptions": ["Assumes sequential delivery."],
        },
    )


def _sample_architecture_dict() -> dict[str, object]:
    return {
        "project_summary": "Modular web architecture for the Internal Expense Approval Portal.",
        "architecture_style": "Modular Monolith with REST API",
        "system_architecture": (
            "A React SPA communicates over HTTPS with a Python backend API, "
            "authenticated via Enterprise SSO, backed by PostgreSQL and object storage."
        ),
        "components": [
            {
                "id": "COMP-001",
                "name": "Web Portal Frontend",
                "component_type": "frontend",
                "responsibilities": ["Render claim forms and manager review dashboard"],
                "interfaces": ["HTTPS/JSON"],
                "external_integrations": [],
            },
            {
                "id": "COMP-002",
                "name": "Expense API Service",
                "component_type": "backend",
                "responsibilities": [
                    "Validate claims and receipts",
                    "Enforce 48-hour approval workflow",
                ],
                "interfaces": ["REST API"],
                "external_integrations": ["Enterprise SSO"],
            },
            {
                "id": "COMP-003",
                "name": "Relational Database",
                "component_type": "database",
                "responsibilities": ["Persist users, expense claims, and audit records"],
                "interfaces": ["SQL"],
                "external_integrations": [],
            },
        ],
        "component_interactions": [
            {
                "source_component_id": "COMP-001",
                "target_component_id": "COMP-002",
                "interaction_type": "HTTPS/REST",
                "data_flow": "Submits claims and retrieves review queues",
            },
            {
                "source_component_id": "COMP-002",
                "target_component_id": "COMP-003",
                "interaction_type": "SQL",
                "data_flow": "Reads and writes expense claim and approval records",
            },
        ],
        "external_integrations": ["Enterprise SSO Provider"],
        "database_design": {
            "recommended_technology": "PostgreSQL",
            "justification": "ACID guarantees for financial expense approvals.",
            "tables": [
                {
                    "name": "employees",
                    "description": "Authenticated employees and managers.",
                    "columns": [
                        {
                            "name": "id",
                            "data_type": "UUID",
                            "nullable": False,
                            "is_primary_key": True,
                            "is_unique": True,
                            "foreign_key": None,
                            "constraints": ["PRIMARY KEY"],
                        },
                        {
                            "name": "email",
                            "data_type": "VARCHAR(255)",
                            "nullable": False,
                            "is_primary_key": False,
                            "is_unique": True,
                            "foreign_key": None,
                            "constraints": ["UNIQUE", "NOT NULL"],
                        },
                    ],
                    "indexes": ["idx_employees_email"],
                },
                {
                    "name": "expense_claims",
                    "description": "Submitted travel expense claims.",
                    "columns": [
                        {
                            "name": "id",
                            "data_type": "UUID",
                            "nullable": False,
                            "is_primary_key": True,
                            "is_unique": True,
                            "foreign_key": None,
                            "constraints": ["PRIMARY KEY"],
                        },
                        {
                            "name": "employee_id",
                            "data_type": "UUID",
                            "nullable": False,
                            "is_primary_key": False,
                            "is_unique": False,
                            "foreign_key": "employees.id",
                            "constraints": ["NOT NULL", "REFERENCES employees(id)"],
                        },
                        {
                            "name": "status",
                            "data_type": "VARCHAR(32)",
                            "nullable": False,
                            "is_primary_key": False,
                            "is_unique": False,
                            "foreign_key": None,
                            "constraints": ["NOT NULL"],
                        },
                    ],
                    "indexes": ["idx_claims_employee_id", "idx_claims_status"],
                },
            ],
            "relationships": [
                {
                    "from_table": "expense_claims",
                    "from_column": "employee_id",
                    "to_table": "employees",
                    "to_column": "id",
                    "relationship_type": "many_to_one",
                    "description": "Each claim belongs to one employee.",
                }
            ],
            "index_recommendations": ["Index expense_claims(status, employee_id)"],
        },
        "api_design": {
            "api_style": "REST",
            "authentication_strategy": "OIDC/SSO Bearer JWT",
            "endpoints": [
                {
                    "name": "Create Expense Claim",
                    "method": "POST",
                    "path": "/api/v1/claims",
                    "description": "Submit a travel expense claim with receipt metadata.",
                    "authentication_required": True,
                    "parameters": [],
                    "request_body": {"amount": "number", "receipt_url": "string"},
                    "responses": [
                        {
                            "status_code": 201,
                            "description": "Claim created",
                            "schema_example": {"id": "uuid", "status": "submitted"},
                        }
                    ],
                    "error_responses": [
                        {
                            "status_code": 400,
                            "description": "Validation error",
                            "schema_example": {"detail": "Invalid claim payload"},
                        },
                        {
                            "status_code": 401,
                            "description": "Unauthorized",
                            "schema_example": {"detail": "Authentication required"},
                        },
                    ],
                },
                {
                    "name": "Review Expense Claim",
                    "method": "PATCH",
                    "path": "/api/v1/claims/{claim_id}",
                    "description": "Approve or reject a submitted claim.",
                    "authentication_required": True,
                    "parameters": [
                        {
                            "name": "claim_id",
                            "location": "path",
                            "data_type": "UUID",
                            "required": True,
                            "description": "Target claim identifier",
                        }
                    ],
                    "request_body": {"decision": "approved|rejected"},
                    "responses": [
                        {
                            "status_code": 200,
                            "description": "Claim updated",
                            "schema_example": {"id": "uuid", "status": "approved"},
                        }
                    ],
                    "error_responses": [
                        {
                            "status_code": 404,
                            "description": "Claim not found",
                            "schema_example": {"detail": "Claim not found"},
                        }
                    ],
                },
            ],
        },
        "technology_stack": [
            {
                "category": "frontend",
                "technology": "React + TypeScript",
                "justification": "Strong component model for structured forms and dashboards.",
                "source": "recommended",
            },
            {
                "category": "backend",
                "technology": "FastAPI (Python 3.11+)",
                "justification": "High-performance typed REST APIs with OpenAPI support.",
                "source": "recommended",
            },
            {
                "category": "database",
                "technology": "PostgreSQL",
                "justification": "Strong relational integrity for claims and audit history.",
                "source": "recommended",
            },
            {
                "category": "deployment",
                "technology": "Docker Containers",
                "justification": "Portable deployment across environments.",
                "source": "assumption",
            },
        ],
        "diagrams": [
            {
                "diagram_type": "system_architecture",
                "title": "System Architecture",
                "mermaid_code": "flowchart TD\n  COMP001[Web Portal] --> COMP002[Expense API]\n  COMP002 --> COMP003[(PostgreSQL)]",
            },
            {
                "diagram_type": "component_interaction",
                "title": "Component Interactions",
                "mermaid_code": "sequenceDiagram\n  participant UI as Web Portal\n  participant API as Expense API\n  participant DB as PostgreSQL\n  UI->>API: POST /api/v1/claims\n  API->>DB: INSERT expense_claims",
            },
            {
                "diagram_type": "database_er",
                "title": "Database ER Diagram",
                "mermaid_code": "erDiagram\n  employees ||--o{ expense_claims : submits",
            },
        ],
        "technical_decisions": [
            {
                "id": "TD-001",
                "title": "Modular Monolith Backend",
                "decision": "Deploy a modular monolith API instead of microservices.",
                "rationale": "Simplifies transactions and matches initial scope.",
                "source": "recommended",
            }
        ],
        "technical_constraints": ["Must be delivered as a web portal."],
        "security_considerations": ["Enforce SSO token validation on every endpoint."],
        "scalability_considerations": ["Stateless API tier behind load balancer."],
        "reliability_considerations": ["Automated database backups and health checks."],
        "architecture_risks": [
            {
                "id": "ARSK-001",
                "description": "SSO claims mismatch could block user role resolution.",
                "impact": "high",
                "mitigation": "Verify SSO attribute mapping during TASK-001.",
            }
        ],
        "assumptions": ["Receipts will be stored in encrypted object storage."],
    }


class TestArchitectureDesignAgent(unittest.TestCase):
    """Automated unit tests for ArchitectureDesignAgent."""

    def setUp(self) -> None:
        clear_shared_llm_cache()

    def tearDown(self) -> None:
        clear_shared_llm_cache()

    def test_agent_initialization_identity_and_prompt(self) -> None:
        config = AppConfig(control_tower_events_enabled=False)
        with ArchitectureDesignAgent(config=config) as agent:
            self.assertEqual(agent.agent_id, "architecture_agent")
            self.assertEqual(agent.name, "Architecture Design Agent")
            prompt = agent.get_system_prompt()
            self.assertEqual(prompt, ARCHITECTURE_DESIGN_SYSTEM_PROMPT)
            self.assertIn("Software Architect", prompt)
            self.assertIn("database_er", prompt)

    @patch("agents.common.llm.ChatNVIDIA")
    def test_valid_srs_and_plan_generates_architecture_and_events(
        self, mock_chat_nvidia: MagicMock
    ) -> None:
        arch_dict = _sample_architecture_dict()
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=json.dumps(arch_dict))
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
            with ArchitectureDesignAgent(
                config=config, event_reporter=reporter
            ) as agent:
                output = agent.run(
                    AgentInput(
                        task_id="arch-task-001",
                        workflow_id="wf-enterprise-01",
                        dependencies=["requirement_agent", "planning_agent"],
                        payload={
                            "srs": _sample_srs(),
                            "project_plan": _sample_plan(),
                        },
                    )
                )

        mock_chat_nvidia.assert_called_once()
        mock_llm.invoke.assert_called_once()
        sent_messages = mock_llm.invoke.call_args[0][0]
        self.assertEqual(sent_messages[0].content, ARCHITECTURE_DESIGN_SYSTEM_PROMPT)
        self.assertIn("FR-001", sent_messages[1].content)
        self.assertIn("TASK-001", sent_messages[1].content)

        self.assertIsInstance(output, AgentOutput)
        self.assertEqual(output.status, "completed")
        self.assertEqual(output.agent_id, "architecture_agent")
        self.assertEqual(output.task_id, "arch-task-001")
        self.assertEqual(output.workflow_id, "wf-enterprise-01")
        self.assertIsNone(output.error)
        self.assertIn("architecture_design", output.result)

        design = ArchitectureDesign(**output.result["architecture_design"])
        self.assertEqual(len(design.components), 3)
        self.assertEqual(len(design.database_design.tables), 2)
        self.assertEqual(len(design.api_design.endpoints), 2)
        self.assertEqual(len(design.diagrams), 3)

        self.assertEqual(len(emitted_events), 2)
        for event, expected_type in zip(
            emitted_events, ("task_started", "task_completed")
        ):
            self.assertEqual(set(event.keys()), EXPECTED_EVENT_FIELDS)
            self.assertEqual(event["event_type"], expected_type)
            self.assertEqual(event["agent_id"], "architecture_agent")
            self.assertEqual(event["task_id"], "arch-task-001")
            self.assertEqual(event["workflow_id"], "wf-enterprise-01")
            self.assertEqual(
                event["dependencies"], ["requirement_agent", "planning_agent"]
            )

    def test_invalid_or_incompatible_srs_input_fails_cleanly(self) -> None:
        mock_llm = MagicMock()
        config = AppConfig(control_tower_events_enabled=False)
        plan_dict = _sample_plan().model_dump(mode="json")

        with ArchitectureDesignAgent(config=config, llm=mock_llm) as agent:
            # Missing SRS
            missing_srs = agent.run(
                {"task_id": "arch-bad-srs-1", "payload": {"project_plan": plan_dict}}
            )
            self.assertEqual(missing_srs.status, "failed")
            self.assertIn("Invalid architecture design payload", missing_srs.error or "")

            # Insufficient SRS (no objectives or requirements)
            insufficient_srs = agent.run(
                {
                    "task_id": "arch-bad-srs-2",
                    "payload": {
                        "srs": {"project_summary": "Only summary provided."},
                        "project_plan": plan_dict,
                    },
                }
            )
            self.assertEqual(insufficient_srs.status, "failed")
            self.assertIn(
                "at least one objective, functional requirement",
                insufficient_srs.error or "",
            )

            # Incompatible SRS and Project Plan (task references unknown requirement ID)
            mismatched_srs = _sample_srs().model_copy(
                update={"functional_requirements": [], "non_functional_requirements": []}
            )
            incompatible = agent.run(
                {
                    "task_id": "arch-bad-srs-3",
                    "payload": {
                        "srs": mismatched_srs.model_dump(mode="json"),
                        "project_plan": plan_dict,
                    },
                }
            )
            # Only AC-001 exists in mismatched_srs, so TASK-001 referencing NFR-001 fails.
            self.assertEqual(incompatible.status, "failed")
            self.assertIn("Incompatible SRS and Project Plan", incompatible.error or "")

        mock_llm.invoke.assert_not_called()

    def test_invalid_project_plan_input_fails_cleanly(self) -> None:
        mock_llm = MagicMock()
        config = AppConfig(control_tower_events_enabled=False)
        srs_dict = _sample_srs().model_dump(mode="json")

        with ArchitectureDesignAgent(config=config, llm=mock_llm) as agent:
            missing_plan = agent.run(
                {"task_id": "arch-bad-plan-1", "payload": {"srs": srs_dict}}
            )
            self.assertEqual(missing_plan.status, "failed")
            self.assertIn("Invalid architecture design payload", missing_plan.error or "")

            empty_tasks_plan = agent.run(
                {
                    "task_id": "arch-bad-plan-2",
                    "payload": {
                        "srs": srs_dict,
                        "project_plan": {
                            "project_summary": "Plan",
                            "tasks": [],
                            "estimated_timeline": {"total_estimated_duration": "1 week"},
                        },
                    },
                }
            )
            self.assertEqual(empty_tasks_plan.status, "failed")
            self.assertIn(
                "Invalid architecture design payload", empty_tasks_plan.error or ""
            )

        mock_llm.invoke.assert_not_called()

    def test_malformed_llm_response_and_truncation_report_task_failed(self) -> None:
        emitted_events: list[dict[str, object]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            emitted_events.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200)

        for raw_reply in ("", "not-valid-json"):
            emitted_events.clear()
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = MagicMock(content=raw_reply)
            config = AppConfig(
                control_tower_events_enabled=True,
                control_tower_retry_delay_seconds=0.0,
            )
            with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
                reporter = EventReporter(config=config, client=http_client)
                with ArchitectureDesignAgent(
                    config=config, llm=mock_llm, event_reporter=reporter
                ) as agent:
                    output = agent.run(
                        {
                            "task_id": "arch-malformed",
                            "workflow_id": "wf-err",
                            "payload": {
                                "srs": _sample_srs(),
                                "project_plan": _sample_plan(),
                            },
                        }
                    )

            self.assertEqual(output.status, "failed")
            self.assertEqual(
                [e["event_type"] for e in emitted_events],
                ["task_started", "task_failed"],
            )

    def test_missing_required_architecture_sections_rejected(self) -> None:
        missing_components = _sample_architecture_dict()
        missing_components["components"] = []
        with self.assertRaises(ValidationError):
            ArchitectureDesign(**missing_components)

        missing_tech = _sample_architecture_dict()
        missing_tech["technology_stack"] = []
        with self.assertRaises(ValidationError):
            ArchitectureDesign(**missing_tech)

        missing_diagram = _sample_architecture_dict()
        missing_diagram["diagrams"] = missing_diagram["diagrams"][:2]  # type: ignore[index]
        with self.assertRaises(ValidationError) as ctx:
            ArchitectureDesign(**missing_diagram)
        self.assertIn("Missing required Mermaid diagrams", str(ctx.exception))

    def test_duplicate_component_ids_rejected(self) -> None:
        bad_arch = _sample_architecture_dict()
        comps = copy.deepcopy(bad_arch["components"])  # type: ignore[arg-type]
        comps[1]["id"] = "COMP-001"
        bad_arch["components"] = comps
        with self.assertRaises(ValidationError) as ctx:
            ArchitectureDesign(**bad_arch)
        self.assertIn("Duplicate component identifier", str(ctx.exception))

    def test_invalid_database_references_rejected(self) -> None:
        # Unknown foreign key table/column
        bad_fk = _sample_architecture_dict()
        db = copy.deepcopy(bad_fk["database_design"])  # type: ignore[arg-type]
        db["tables"][1]["columns"][1]["foreign_key"] = "nonexistent_table.id"
        bad_fk["database_design"] = db
        with self.assertRaises(ValidationError) as fk_ctx:
            ArchitectureDesign(**bad_fk)
        self.assertIn("unknown table", str(fk_ctx.exception))

        # Unknown relationship column
        bad_rel = _sample_architecture_dict()
        db_rel = copy.deepcopy(bad_rel["database_design"])  # type: ignore[arg-type]
        db_rel["relationships"][0]["from_column"] = "missing_col"
        bad_rel["database_design"] = db_rel
        with self.assertRaises(ValidationError) as rel_ctx:
            ArchitectureDesign(**bad_rel)
        self.assertIn("unknown column", str(rel_ctx.exception))

        # Table missing primary key
        no_pk = _sample_architecture_dict()
        db_nopk = copy.deepcopy(no_pk["database_design"])  # type: ignore[arg-type]
        db_nopk["tables"][0]["columns"][0]["is_primary_key"] = False
        no_pk["database_design"] = db_nopk
        with self.assertRaises(ValidationError) as pk_ctx:
            ArchitectureDesign(**no_pk)
        self.assertIn("primary key", str(pk_ctx.exception))

    def test_invalid_api_definitions_rejected(self) -> None:
        # Path without leading slash
        bad_path = _sample_architecture_dict()
        api = copy.deepcopy(bad_path["api_design"])  # type: ignore[arg-type]
        api["endpoints"][0]["path"] = "api/v1/claims"
        bad_path["api_design"] = api
        with self.assertRaises(ValidationError) as path_ctx:
            ArchitectureDesign(**bad_path)
        self.assertIn("must start with '/'", str(path_ctx.exception))

        # Unsupported HTTP method
        bad_method = _sample_architecture_dict()
        api_m = copy.deepcopy(bad_method["api_design"])  # type: ignore[arg-type]
        api_m["endpoints"][0]["method"] = "TRACE"
        bad_method["api_design"] = api_m
        with self.assertRaises(ValidationError):
            ArchitectureDesign(**bad_method)

        # Duplicate endpoint route
        dup_route = _sample_architecture_dict()
        api_dup = copy.deepcopy(dup_route["api_design"])  # type: ignore[arg-type]
        api_dup["endpoints"][1]["method"] = "POST"
        api_dup["endpoints"][1]["path"] = "/api/v1/claims"
        dup_route["api_design"] = api_dup
        with self.assertRaises(ValidationError) as dup_ctx:
            ArchitectureDesign(**dup_route)
        self.assertIn("Duplicate API endpoint", str(dup_ctx.exception))

    def test_mermaid_diagram_validation(self) -> None:
        valid_design = ArchitectureDesign(**_sample_architecture_dict())
        by_type = {d.diagram_type: d.mermaid_code for d in valid_design.diagrams}
        self.assertTrue(by_type["system_architecture"].startswith("flowchart TD"))
        self.assertTrue(by_type["component_interaction"].startswith("sequenceDiagram"))
        self.assertTrue(by_type["database_er"].startswith("erDiagram"))

        bad_mermaid = _sample_architecture_dict()
        diagrams = copy.deepcopy(bad_mermaid["diagrams"])  # type: ignore[arg-type]
        diagrams[0]["mermaid_code"] = "Not valid mermaid diagram text"
        bad_mermaid["diagrams"] = diagrams
        with self.assertRaises(ValidationError) as ctx:
            ArchitectureDesign(**bad_mermaid)
        self.assertIn("valid Mermaid diagram", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
