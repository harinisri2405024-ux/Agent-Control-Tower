"""Pydantic input and structured architecture output schemas for Architecture Design Agent."""

from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from agents.planning_agent.schemas import ProjectPlan
from agents.requirement_agent.schemas import SoftwareRequirementsSpecification

HTTPMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
ParamLocation = Literal["path", "query", "header", "cookie", "body", "form"]
RelationshipType = Literal["one_to_one", "one_to_many", "many_to_one", "many_to_many"]
DecisionSource = Literal["client_specified", "recommended", "assumption"]
DiagramType = Literal["system_architecture", "component_interaction", "database_er"]
RiskImpact = Literal["critical", "high", "medium", "low"]

_MERMAID_HEADER_RE = re.compile(
    r"^(?:flowchart|graph|sequenceDiagram|erDiagram|classDiagram|stateDiagram(?:-v2)?|C4Context)\b"
)


def _require_non_empty(value: str, field_name: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty.")
    return stripped


def _strip_mermaid_preamble(code: str) -> str:
    """Return the first non-comment, non-frontmatter line of Mermaid source."""
    lines = code.strip().splitlines()
    idx = 0
    if idx < len(lines) and lines[idx].strip() == "---":
        idx += 1
        while idx < len(lines) and lines[idx].strip() != "---":
            idx += 1
        idx += 1
    while idx < len(lines):
        stripped = lines[idx].strip()
        if stripped and not stripped.startswith("%%"):
            return stripped
        idx += 1
    return ""


class ArchitectureDesignRequest(BaseModel):
    """Validated input payload consuming Agent 1's SRS and Agent 2's Project Plan."""

    srs: SoftwareRequirementsSpecification = Field(
        ...,
        description="Structured Software Requirements Specification from Agent 1.",
    )
    project_plan: ProjectPlan = Field(
        ...,
        description="Structured Project Plan from Agent 2.",
    )
    additional_context: Optional[str] = Field(
        default=None,
        description="Optional extra architectural context.",
    )

    @model_validator(mode="before")
    @classmethod
    def _normalize_aliases(cls, data: object) -> object:
        """Allow 'plan' as an alias for 'project_plan' when omitted."""
        if isinstance(data, dict) and "project_plan" not in data and "plan" in data:
            copied = dict(data)
            copied["project_plan"] = copied.pop("plan")
            return copied
        return data

    @model_validator(mode="after")
    def _validate_sufficiency_and_compatibility(self) -> "ArchitectureDesignRequest":
        """Ensure SRS and Project Plan carry sufficient, compatible information."""
        has_requirements = bool(
            self.srs.functional_requirements
            or self.srs.non_functional_requirements
            or self.srs.project_objectives
        )
        if not has_requirements:
            raise ValueError(
                "SRS must contain at least one objective, functional requirement, "
                "or non-functional requirement for architecture design."
            )

        defined_ids: set[str] = {
            *{item.id for item in self.srs.functional_requirements},
            *{item.id for item in self.srs.non_functional_requirements},
            *{item.id for item in self.srs.acceptance_criteria},
            *{item.id for item in self.srs.project_risks},
            *{item.id for item in self.srs.missing_or_unclear_requirements},
        }
        for task in self.project_plan.tasks:
            for req_id in task.requirement_ids:
                if req_id not in defined_ids:
                    raise ValueError(
                        f"Incompatible SRS and Project Plan: task {task.id!r} "
                        f"references unknown requirement ID {req_id!r}."
                    )
        return self


class ArchitectureComponent(BaseModel):
    """Major logical or deployable system component."""

    id: str
    name: str
    component_type: str
    responsibilities: list[str] = Field(default_factory=list)
    interfaces: list[str] = Field(default_factory=list)
    external_integrations: list[str] = Field(default_factory=list)

    @field_validator("id", "name", "component_type")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))


class ComponentInteraction(BaseModel):
    """Directed interaction and data flow between two components."""

    source_component_id: str
    target_component_id: str
    interaction_type: str
    data_flow: str

    @field_validator(
        "source_component_id", "target_component_id", "interaction_type", "data_flow"
    )
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))


class DatabaseColumn(BaseModel):
    """Column specification for a database table."""

    name: str
    data_type: str
    nullable: bool = False
    is_primary_key: bool = False
    is_unique: bool = False
    foreign_key: Optional[str] = None
    constraints: list[str] = Field(default_factory=list)

    @field_validator("name", "data_type")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @field_validator("foreign_key", mode="before")
    @classmethod
    def _normalize_fk(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value


class DatabaseTable(BaseModel):
    """Relational/logical table or collection schema."""

    name: str
    description: str = ""
    columns: list[DatabaseColumn] = Field(default_factory=list)
    indexes: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        return _require_non_empty(value, "name")

    @model_validator(mode="after")
    def _validate_columns_and_pk(self) -> "DatabaseTable":
        if not self.columns:
            raise ValueError(f"Database table {self.name!r} must define at least one column.")
        seen_cols: set[str] = set()
        has_pk = False
        for col in self.columns:
            if col.name in seen_cols:
                raise ValueError(
                    f"Duplicate column name {col.name!r} in table {self.name!r}."
                )
            seen_cols.add(col.name)
            if col.is_primary_key:
                has_pk = True
        if not has_pk:
            raise ValueError(
                f"Database table {self.name!r} must define at least one primary key column."
            )
        return self


class DatabaseRelationship(BaseModel):
    """Relationship between two database tables and columns."""

    from_table: str
    from_column: str
    to_table: str
    to_column: str
    relationship_type: RelationshipType
    description: str = ""

    @field_validator("from_table", "from_column", "to_table", "to_column")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @field_validator("relationship_type", mode="before")
    @classmethod
    def _normalize_relationship_type(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower().replace("-", "_")
        return value


class DatabaseDesign(BaseModel):
    """Database technology selection, tables, relationships, and indexes."""

    recommended_technology: str
    justification: str = ""
    tables: list[DatabaseTable] = Field(default_factory=list)
    relationships: list[DatabaseRelationship] = Field(default_factory=list)
    index_recommendations: list[str] = Field(default_factory=list)

    @field_validator("recommended_technology")
    @classmethod
    def _validate_tech(cls, value: str) -> str:
        return _require_non_empty(value, "recommended_technology")

    @model_validator(mode="after")
    def _validate_tables_and_references(self) -> "DatabaseDesign":
        table_columns: dict[str, set[str]] = {}
        for table in self.tables:
            if table.name in table_columns:
                raise ValueError(f"Duplicate database table name {table.name!r}.")
            table_columns[table.name] = {col.name for col in table.columns}

        for table in self.tables:
            for col in table.columns:
                if col.foreign_key is not None:
                    if "." not in col.foreign_key:
                        raise ValueError(
                            f"Foreign key {col.foreign_key!r} on {table.name}.{col.name} "
                            "must use 'table.column' format."
                        )
                    target_table, target_col = col.foreign_key.split(".", 1)
                    if target_table not in table_columns:
                        raise ValueError(
                            f"Foreign key on {table.name}.{col.name} references unknown "
                            f"table {target_table!r}."
                        )
                    if target_col not in table_columns[target_table]:
                        raise ValueError(
                            f"Foreign key on {table.name}.{col.name} references unknown "
                            f"column {target_table}.{target_col}."
                        )

        for rel in self.relationships:
            if rel.from_table not in table_columns:
                raise ValueError(
                    f"Database relationship references unknown from_table {rel.from_table!r}."
                )
            if rel.from_column not in table_columns[rel.from_table]:
                raise ValueError(
                    f"Database relationship references unknown column "
                    f"{rel.from_table}.{rel.from_column}."
                )
            if rel.to_table not in table_columns:
                raise ValueError(
                    f"Database relationship references unknown to_table {rel.to_table!r}."
                )
            if rel.to_column not in table_columns[rel.to_table]:
                raise ValueError(
                    f"Database relationship references unknown column "
                    f"{rel.to_table}.{rel.to_column}."
                )
        return self


class APIParameter(BaseModel):
    """Parameter specification for an API endpoint."""

    name: str
    location: ParamLocation = "query"
    data_type: str
    required: bool = True
    description: str = ""

    @field_validator("name", "data_type")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @field_validator("location", mode="before")
    @classmethod
    def _normalize_location(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value


class APIResponse(BaseModel):
    """HTTP response definition for an endpoint."""

    status_code: int = Field(..., ge=100, le=599)
    description: str
    schema_example: dict[str, Any] = Field(default_factory=dict)

    @field_validator("description")
    @classmethod
    def _validate_description(cls, value: str) -> str:
        return _require_non_empty(value, "description")


class APIEndpoint(BaseModel):
    """REST/HTTP API endpoint specification."""

    name: str
    method: HTTPMethod
    path: str
    description: str
    authentication_required: bool = True
    parameters: list[APIParameter] = Field(default_factory=list)
    request_body: Optional[dict[str, Any]] = None
    responses: list[APIResponse] = Field(default_factory=list)
    error_responses: list[APIResponse] = Field(default_factory=list)

    @field_validator("name", "description")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @field_validator("method", mode="before")
    @classmethod
    def _normalize_method(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("path")
    @classmethod
    def _validate_path(cls, value: str) -> str:
        stripped = _require_non_empty(value, "path")
        if not stripped.startswith("/"):
            raise ValueError(f"API endpoint path {stripped!r} must start with '/'.")
        return stripped

    @model_validator(mode="after")
    def _require_responses(self) -> "APIEndpoint":
        if not self.responses:
            raise ValueError(
                f"API endpoint {self.method} {self.path} must define at least one response."
            )
        return self


class APIDesign(BaseModel):
    """Application API specification."""

    api_style: str = "REST"
    authentication_strategy: str
    endpoints: list[APIEndpoint] = Field(default_factory=list)

    @field_validator("api_style", "authentication_strategy")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @model_validator(mode="after")
    def _validate_unique_endpoints(self) -> "APIDesign":
        seen_routes: set[tuple[str, str]] = set()
        for endpoint in self.endpoints:
            route = (endpoint.method, endpoint.path)
            if route in seen_routes:
                raise ValueError(
                    f"Duplicate API endpoint definition: {endpoint.method} {endpoint.path}."
                )
            seen_routes.add(route)
        return self


class TechnologyRecommendation(BaseModel):
    """Recommended technology choice and justification."""

    category: str
    technology: str
    justification: str
    source: DecisionSource = "recommended"

    @field_validator("category", "technology", "justification")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))


class ArchitectureDiagram(BaseModel):
    """Editable Mermaid diagram source code."""

    diagram_type: DiagramType
    title: str
    mermaid_code: str

    @field_validator("title")
    @classmethod
    def _validate_title(cls, value: str) -> str:
        return _require_non_empty(value, "title")

    @field_validator("mermaid_code")
    @classmethod
    def _validate_mermaid(cls, value: str) -> str:
        stripped = _require_non_empty(value, "mermaid_code")
        first_line = _strip_mermaid_preamble(stripped)
        if not _MERMAID_HEADER_RE.match(first_line):
            raise ValueError(
                "mermaid_code must start with a valid Mermaid diagram declaration "
                "(e.g., flowchart, graph, sequenceDiagram, erDiagram)."
            )
        return stripped


class TechnicalDecision(BaseModel):
    """Recorded architectural decision and rationale."""

    id: str
    title: str
    decision: str
    rationale: str
    source: DecisionSource = "recommended"

    @field_validator("id", "title", "decision", "rationale")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))


class ArchitectureRisk(BaseModel):
    """Architectural risk with impact and mitigation strategy."""

    id: str
    description: str
    impact: RiskImpact = "medium"
    mitigation: str

    @field_validator("id", "description", "mitigation")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @field_validator("impact", mode="before")
    @classmethod
    def _normalize_impact(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value


class ArchitectureDesign(BaseModel):
    """Complete, validated system architecture output."""

    project_summary: str
    architecture_style: str
    system_architecture: str
    components: list[ArchitectureComponent] = Field(default_factory=list)
    component_interactions: list[ComponentInteraction] = Field(default_factory=list)
    external_integrations: list[str] = Field(default_factory=list)
    database_design: DatabaseDesign
    api_design: APIDesign
    technology_stack: list[TechnologyRecommendation] = Field(default_factory=list)
    diagrams: list[ArchitectureDiagram] = Field(default_factory=list)
    technical_decisions: list[TechnicalDecision] = Field(default_factory=list)
    technical_constraints: list[str] = Field(default_factory=list)
    security_considerations: list[str] = Field(default_factory=list)
    scalability_considerations: list[str] = Field(default_factory=list)
    reliability_considerations: list[str] = Field(default_factory=list)
    architecture_risks: list[ArchitectureRisk] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)

    @field_validator("project_summary", "architecture_style", "system_architecture")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        return _require_non_empty(value, getattr(info, "field_name", "field"))

    @model_validator(mode="after")
    def _validate_architecture_integrity(self) -> "ArchitectureDesign":
        if not self.components:
            raise ValueError("ArchitectureDesign must define at least one component.")
        if not self.technology_stack:
            raise ValueError(
                "ArchitectureDesign must include at least one technology recommendation."
            )

        component_ids: set[str] = set()
        for comp in self.components:
            if comp.id in component_ids:
                raise ValueError(f"Duplicate component identifier {comp.id!r}.")
            component_ids.add(comp.id)

        for interaction in self.component_interactions:
            if interaction.source_component_id not in component_ids:
                raise ValueError(
                    f"Component interaction references unknown source_component_id "
                    f"{interaction.source_component_id!r}."
                )
            if interaction.target_component_id not in component_ids:
                raise ValueError(
                    f"Component interaction references unknown target_component_id "
                    f"{interaction.target_component_id!r}."
                )

        decision_ids: set[str] = set()
        for decision in self.technical_decisions:
            if decision.id in decision_ids:
                raise ValueError(f"Duplicate technical decision identifier {decision.id!r}.")
            decision_ids.add(decision.id)

        risk_ids: set[str] = set()
        for risk in self.architecture_risks:
            if risk.id in risk_ids:
                raise ValueError(f"Duplicate architecture risk identifier {risk.id!r}.")
            risk_ids.add(risk.id)

        required_diagrams = {
            "system_architecture",
            "component_interaction",
            "database_er",
        }
        present_diagrams = {d.diagram_type for d in self.diagrams}
        missing_diagrams = sorted(required_diagrams - present_diagrams)
        if missing_diagrams:
            raise ValueError(
                f"Missing required Mermaid diagrams: {', '.join(missing_diagrams)}."
            )
        return self
