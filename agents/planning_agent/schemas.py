"""Pydantic input and structured project plan output schemas for Project Planning Agent."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from agents.requirement_agent.schemas import SoftwareRequirementsSpecification

PriorityLevel = Literal["critical", "high", "medium", "low"]


def _require_non_empty_str(value: str, field_name: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty.")
    return stripped


def _normalize_priority(value: str) -> str:
    return value.strip().lower()


class ProjectPlanningRequest(BaseModel):
    """Validated input payload accepting an SRS from the Requirement Analysis Agent."""

    srs: SoftwareRequirementsSpecification = Field(
        ...,
        description="Structured Software Requirements Specification from Agent 1.",
    )
    additional_context: Optional[str] = Field(
        default=None,
        description="Optional extra planning context.",
    )
    planning_constraints: list[str] = Field(
        default_factory=list,
        description="Optional additional planning-level constraints.",
    )

    @model_validator(mode="before")
    @classmethod
    def _accept_srs_directly(cls, data: object) -> object:
        """Accept either {'srs': ...} or a direct SRS model/dictionary."""
        if isinstance(data, SoftwareRequirementsSpecification):
            return {"srs": data}
        if isinstance(data, dict) and "srs" not in data:
            srs_keys = {
                "project_summary",
                "project_objectives",
                "functional_requirements",
                "non_functional_requirements",
                "acceptance_criteria",
            }
            if any(key in data for key in srs_keys):
                return {"srs": data}
        return data


class Subtask(BaseModel):
    """Granular work item nested under a PlannedTask."""

    id: str
    title: str
    description: str = ""

    @field_validator("id", "title")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)


class PlannedTask(BaseModel):
    """Individual project task with priority, subtasks, and duration estimate."""

    id: str
    title: str
    description: str
    priority: PriorityLevel = "medium"
    subtasks: list[Subtask] = Field(default_factory=list)
    estimated_duration: str
    estimated_effort_hours: Optional[float] = Field(default=None, gt=0.0)
    requirement_ids: list[str] = Field(default_factory=list)

    @field_validator("id", "title", "description", "estimated_duration")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)

    @field_validator("priority", mode="before")
    @classmethod
    def _normalize_priority_value(cls, value: object) -> object:
        if isinstance(value, str):
            return _normalize_priority(value)
        return value


class TaskDependency(BaseModel):
    """Directed dependency edge indicating task_id requires depends_on_task_id."""

    task_id: str
    depends_on_task_id: str
    dependency_type: str = "finish_to_start"
    rationale: Optional[str] = None

    @field_validator("task_id", "depends_on_task_id", "dependency_type")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)

    @model_validator(mode="after")
    def _reject_self_dependency(self) -> "TaskDependency":
        if self.task_id == self.depends_on_task_id:
            raise ValueError(
                f"Self-dependency is not allowed: task {self.task_id!r} cannot depend on itself."
            )
        return self


class ProjectMilestone(BaseModel):
    """Project milestone grouping associated tasks and expected completion point."""

    id: str
    name: str
    description: str = ""
    task_ids: list[str] = Field(default_factory=list)
    expected_completion_point: str

    @field_validator("id", "name", "expected_completion_point")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)


class ResourceSuggestion(BaseModel):
    """Suggested role, skills, and allocation assumption for planned work."""

    role: str
    required_skills: list[str] = Field(default_factory=list)
    suggested_allocation: str
    assigned_task_ids: list[str] = Field(default_factory=list)

    @field_validator("role", "suggested_allocation")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)


class TimelineEstimate(BaseModel):
    """Estimated total project duration and explicit estimation assumptions."""

    total_estimated_duration: str
    is_estimate: bool = True
    estimation_assumptions: list[str] = Field(default_factory=list)

    @field_validator("total_estimated_duration")
    @classmethod
    def _validate_duration(cls, value: str) -> str:
        return _require_non_empty_str(value, "total_estimated_duration")


class PlanningRisk(BaseModel):
    """Delivery or scheduling risk with potential delay and mitigation."""

    id: str
    description: str
    potential_delay: Optional[str] = None
    impact: PriorityLevel = "medium"
    mitigation: Optional[str] = None

    @field_validator("id", "description")
    @classmethod
    def _validate_required(cls, value: str, info: object) -> str:
        field_name = getattr(info, "field_name", "field")
        return _require_non_empty_str(value, field_name)

    @field_validator("impact", mode="before")
    @classmethod
    def _normalize_impact_value(cls, value: object) -> object:
        if isinstance(value, str):
            return _normalize_priority(value)
        return value


class ProjectPlan(BaseModel):
    """Structured, dependency-validated project plan generated from an SRS."""

    project_summary: str
    tasks: list[PlannedTask] = Field(default_factory=list)
    dependencies: list[TaskDependency] = Field(default_factory=list)
    milestones: list[ProjectMilestone] = Field(default_factory=list)
    resource_suggestions: list[ResourceSuggestion] = Field(default_factory=list)
    estimated_timeline: TimelineEstimate
    planning_risks: list[PlanningRisk] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)

    @field_validator("project_summary")
    @classmethod
    def _validate_summary(cls, value: str) -> str:
        return _require_non_empty_str(value, "project_summary")

    @model_validator(mode="after")
    def _validate_plan_integrity(self) -> "ProjectPlan":
        """Enforce non-empty tasks, unique IDs, valid references, and DAG acyclicity."""
        if not self.tasks:
            raise ValueError("ProjectPlan must contain at least one task.")

        task_ids: set[str] = set()
        for task in self.tasks:
            if task.id in task_ids:
                raise ValueError(f"Duplicate task identifier {task.id!r} in tasks.")
            task_ids.add(task.id)

            subtask_ids: set[str] = set()
            for subtask in task.subtasks:
                if subtask.id in subtask_ids:
                    raise ValueError(
                        f"Duplicate subtask identifier {subtask.id!r} in task {task.id!r}."
                    )
                subtask_ids.add(subtask.id)

        milestone_ids: set[str] = set()
        for milestone in self.milestones:
            if milestone.id in milestone_ids:
                raise ValueError(
                    f"Duplicate milestone identifier {milestone.id!r} in milestones."
                )
            milestone_ids.add(milestone.id)
            for ref_task_id in milestone.task_ids:
                if ref_task_id not in task_ids:
                    raise ValueError(
                        f"Milestone {milestone.id!r} references unknown task {ref_task_id!r}."
                    )

        for resource in self.resource_suggestions:
            for ref_task_id in resource.assigned_task_ids:
                if ref_task_id not in task_ids:
                    raise ValueError(
                        f"Resource suggestion {resource.role!r} references unknown task {ref_task_id!r}."
                    )

        risk_ids: set[str] = set()
        for risk in self.planning_risks:
            if risk.id in risk_ids:
                raise ValueError(
                    f"Duplicate planning risk identifier {risk.id!r} in planning_risks."
                )
            risk_ids.add(risk.id)

        adjacency: dict[str, list[str]] = {tid: [] for tid in task_ids}
        for dep in self.dependencies:
            if dep.task_id not in task_ids:
                raise ValueError(
                    f"Dependency references unknown task_id {dep.task_id!r}."
                )
            if dep.depends_on_task_id not in task_ids:
                raise ValueError(
                    f"Dependency for {dep.task_id!r} references unknown prerequisite task "
                    f"{dep.depends_on_task_id!r}."
                )
            adjacency[dep.task_id].append(dep.depends_on_task_id)

        self._assert_acyclic(adjacency)
        return self

    @staticmethod
    def _assert_acyclic(adjacency: dict[str, list[str]]) -> None:
        """Detect circular dependencies using 3-color DFS."""
        unvisited, visiting, visited = 0, 1, 2
        state: dict[str, int] = {node: unvisited for node in adjacency}
        stack: list[str] = []

        def dfs(node: str) -> None:
            state[node] = visiting
            stack.append(node)
            for prerequisite in adjacency[node]:
                if state[prerequisite] == visiting:
                    cycle_start = stack.index(prerequisite)
                    cycle_path = " -> ".join(stack[cycle_start:] + [prerequisite])
                    raise ValueError(
                        f"Circular dependency detected in task dependencies: {cycle_path}"
                    )
                if state[prerequisite] == unvisited:
                    dfs(prerequisite)
            stack.pop()
            state[node] = visited

        for task_id in adjacency:
            if state[task_id] == unvisited:
                dfs(task_id)
