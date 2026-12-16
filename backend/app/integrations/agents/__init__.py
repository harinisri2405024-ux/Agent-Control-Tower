"""Agent integration contracts, adapter interfaces, and registry exports."""

from app.integrations.agents.adapters import ExternalFrameworkAdapter
from app.integrations.agents.base import BaseAgentAdapter
from app.integrations.agents.contract import (
    AgentEventMessage,
    AgentExecutionState,
    AgentFramework,
    AgentHealthStatus,
    AgentLogEntry,
    AgentRegistrationPayload,
    AgentRuntimeStatus,
    AgentTaskRequest,
    TokenUsage,
)
from app.integrations.agents.nemotron_adapter import (
    REAL_AGENT_SLUGS,
    REAL_AGENT_SPECS,
    AgentControlTowerAgentAdapter,
    create_real_agent_adapter,
    register_real_three_agents,
)
from app.integrations.agents.registry import AgentAdapterRegistry

__all__ = [
    "AgentAdapterRegistry",
    "AgentControlTowerAgentAdapter",
    "AgentEventMessage",
    "AgentExecutionState",
    "AgentFramework",
    "AgentHealthStatus",
    "AgentLogEntry",
    "AgentRegistrationPayload",
    "AgentRuntimeStatus",
    "AgentTaskRequest",
    "BaseAgentAdapter",
    "ExternalFrameworkAdapter",
    "REAL_AGENT_SLUGS",
    "REAL_AGENT_SPECS",
    "TokenUsage",
    "create_real_agent_adapter",
    "register_real_three_agents",
]
