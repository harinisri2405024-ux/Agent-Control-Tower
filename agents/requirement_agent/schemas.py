"""Pydantic input and structured SRS output schemas for Requirement Analysis Agent."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class RequirementAnalysisRequest(BaseModel):
    """Validated input payload for RequirementAnalysisAgent."""

    project_description: str = Field(
        ...,
        description="Client's project description and initial requirements.",
    )
    project_name: Optional[str] = Field(
        default=None,
        description="Optional name or title of the software project.",
    )
    domain: Optional[str] = Field(
        default=None,
        description="Optional business or technical domain.",
    )
    target_users: list[str] = Field(
        default_factory=list,
        description="Optional list of known user groups or stakeholders.",
    )
    constraints: list[str] = Field(
        default_factory=list,
        description="Optional client-specified technical or business constraints.",
    )
    additional_context: Optional[str] = Field(
        default=None,
        description="Optional extra notes or background information.",
    )

    @model_validator(mode="before")
    @classmethod
    def _normalize_description_alias(cls, data: object) -> object:
        """Allow 'description' as an alias when 'project_description' is omitted."""
        if isinstance(data, dict) and "project_description" not in data:
            if "description" in data:
                copied = dict(data)
                copied["project_description"] = copied.pop("description")
                return copied
        return data

    @field_validator("project_description")
    @classmethod
    def _require_non_empty_description(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("project_description must not be empty.")
        return stripped


class StakeholderRole(BaseModel):
    """Identified stakeholder or user role."""

    role: str
    description: str = ""

    @field_validator("role")
    @classmethod
    def _require_non_empty_role(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("role must not be empty.")
        return stripped


class FunctionalRequirement(BaseModel):
    """Individual functional requirement with a unique identifier."""

    id: str
    title: str
    description: str
    priority: str = "medium"
    source: str = "client_provided"

    @field_validator("id", "title", "description")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("FunctionalRequirement field must not be empty.")
        return stripped


class NonFunctionalRequirement(BaseModel):
    """Individual non-functional requirement with a unique identifier."""

    id: str
    category: str
    description: str
    metric: Optional[str] = None

    @field_validator("id", "category", "description")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("NonFunctionalRequirement field must not be empty.")
        return stripped


class ProjectRisk(BaseModel):
    """Identified project risk and optional mitigation note."""

    id: str
    description: str
    impact: str = "medium"
    mitigation: Optional[str] = None

    @field_validator("id", "description")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("ProjectRisk field must not be empty.")
        return stripped


class AcceptanceCriterion(BaseModel):
    """Measurable acceptance criterion linked to requirements."""

    id: str
    requirement_id: Optional[str] = None
    criterion: str

    @field_validator("id", "criterion")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("AcceptanceCriterion field must not be empty.")
        return stripped


class RequirementIssue(BaseModel):
    """Missing, unclear, or conflicting requirement identified during analysis."""

    id: str
    kind: Literal["missing", "unclear", "conflicting"] = "missing"
    description: str

    @field_validator("id", "description")
    @classmethod
    def _require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("RequirementIssue field must not be empty.")
        return stripped


class SoftwareRequirementsSpecification(BaseModel):
    """Structured Software Requirements Specification (SRS) output."""

    project_summary: str
    project_objectives: list[str] = Field(default_factory=list)
    stakeholders_and_roles: list[StakeholderRole] = Field(default_factory=list)
    functional_requirements: list[FunctionalRequirement] = Field(default_factory=list)
    non_functional_requirements: list[NonFunctionalRequirement] = Field(
        default_factory=list
    )
    system_constraints: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    project_risks: list[ProjectRisk] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)
    missing_or_unclear_requirements: list[RequirementIssue] = Field(
        default_factory=list
    )
    clarification_questions: list[str] = Field(default_factory=list)
    clarification_needed: bool = False

    @field_validator("project_summary")
    @classmethod
    def _require_non_empty_summary(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("project_summary must not be empty.")
        return stripped

    @model_validator(mode="after")
    def _validate_unique_identifiers(self) -> "SoftwareRequirementsSpecification":
        """Ensure requirement, risk, issue, and acceptance IDs are unique."""
        for label, items in (
            ("functional_requirements", self.functional_requirements),
            ("non_functional_requirements", self.non_functional_requirements),
            ("project_risks", self.project_risks),
            ("acceptance_criteria", self.acceptance_criteria),
            ("missing_or_unclear_requirements", self.missing_or_unclear_requirements),
        ):
            seen: set[str] = set()
            for item in items:
                if item.id in seen:
                    raise ValueError(f"Duplicate identifier {item.id!r} in {label}.")
                seen.add(item.id)
        return self
