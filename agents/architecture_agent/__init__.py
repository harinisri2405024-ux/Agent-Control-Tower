"""Architecture Design Agent package."""

from agents.architecture_agent.agent import ArchitectureDesignAgent
from agents.architecture_agent.prompts import (
    ARCHITECTURE_DESIGN_SYSTEM_PROMPT,
    build_architecture_design_prompt,
)
from agents.architecture_agent.schemas import (
    APIDesign,
    APIEndpoint,
    APIParameter,
    APIResponse,
    ArchitectureComponent,
    ArchitectureDesign,
    ArchitectureDesignRequest,
    ArchitectureDiagram,
    ArchitectureRisk,
    ComponentInteraction,
    DatabaseColumn,
    DatabaseDesign,
    DatabaseRelationship,
    DatabaseTable,
    TechnicalDecision,
    TechnologyRecommendation,
)

__all__ = [
    "APIDesign",
    "APIEndpoint",
    "APIParameter",
    "APIResponse",
    "ARCHITECTURE_DESIGN_SYSTEM_PROMPT",
    "ArchitectureComponent",
    "ArchitectureDesign",
    "ArchitectureDesignAgent",
    "ArchitectureDesignRequest",
    "ArchitectureDiagram",
    "ArchitectureRisk",
    "ComponentInteraction",
    "DatabaseColumn",
    "DatabaseDesign",
    "DatabaseRelationship",
    "DatabaseTable",
    "TechnicalDecision",
    "TechnologyRecommendation",
    "build_architecture_design_prompt",
]
