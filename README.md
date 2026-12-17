# Agent Control Tower – Enterprise AI Software Lifecycle Automation

Enterprise AI software lifecycle automation powered by **one shared pretrained NVIDIA Nemotron model**, **ten independent specialized AI agents**, and **one centralized Agent Control Tower** for supervision, monitoring, and human-in-the-loop intervention.

## Architectural Overview

### 1. Shared NVIDIA Nemotron Model
Instead of developing or training ten separate AI models, all ten specialized agents share **one centralized NVIDIA Nemotron model configuration** via LangChain (`langchain-nvidia-ai-endpoints`):
- Centralized configuration in [agents/common/config.py](agents/common/config.py) (`AppConfig`, loaded from environment variables / `.env`).
- Shared client factory and instance caching in [agents/common/llm.py](agents/common/llm.py) (`get_shared_llm_client()`, `create_llm_client()`, `invoke_llm()`).
- Every agent inherits from [BaseAgent](agents/common/base_agent.py) and accesses the same shared Nemotron client via `get_llm()` without separate model training or separate model stacks.

### 2. Ten Independent Specialized Agents
Each of the ten lifecycle agents remains an independent specialized module under `agents/`, sharing the underlying NVIDIA Nemotron model while defining its own system prompt/instructions (`system_prompt` / `get_system_prompt()`), task execution logic (`execute()`), input/output structure (`AgentInput` / `AgentOutput`), required tools/integrations (`tools` / `get_tools()`), and agent identity/lifecycle events:

1. **Requirement Analysis Agent** (`agents/requirement_agent/`)
2. **Project Planning Agent** (`agents/planning_agent/`)
3. **Architecture Design Agent** (`agents/architecture_agent/`)
4. **UI/UX Design Agent** (`agents/uiux_agent/`)
5. **Coding Agent** (`agents/coding_agent/`)
6. **Code Review Agent** (`agents/code_review_agent/`)
7. **Testing Agent** (`agents/testing_agent/`)
8. **Security Agent** (`agents/security_agent/`)
9. **Deployment Agent** (`agents/deployment_agent/`)
10. **Monitoring & Maintenance Agent** (`agents/monitoring_agent/`)

> **Status:** `requirement_agent`, `planning_agent`, and `architecture_agent` are implemented (Phase 3 complete); the remaining seven agent directories (`uiux_agent` through `monitoring_agent`) remain package placeholders.

### 3. Agent-to-Control-Tower Communication
All agents report standardized lifecycle events (`task_started`, `task_completed`, `task_failed`) to the Control Tower through [agents/common/event_reporter.py](agents/common/event_reporter.py) using synchronous (`httpx.Client`) and asynchronous (`httpx.AsyncClient`) HTTPX delivery with configurable retries for transient network and HTTP `5xx` errors (no retries on `4xx` client errors) and optional authentication headers.

Every event uses the common nine-field `AgentEvent` schema:
- `agent_id`
- `task_id`
- `workflow_id`
- `status`
- `timestamp`
- `event_type`
- `message`
- `error`
- `dependencies`

### 4. Centralized Agent Control Tower (Separate Supervision System)
The Agent Control Tower is a separate centralized supervision platform (not an eleventh lifecycle agent). Its responsibilities include:
- Monitoring agent execution
- Tracking agent and task statuses
- Managing agent dependencies
- Detecting failures
- Identifying downstream impact
- Supporting recovery suggestions
- Supporting human approval and intervention

### Team Responsibilities
- **Team Member 1 – AI Agent Development** (this codebase): Common foundation, shared Nemotron integration, agent communication client, and the 10 specialized AI agents.
- **Team Member 2 – Control Tower Backend**: FastAPI backend, event ingestion, dependency/status tracking, recovery logic, and supervision APIs.
- **Team Member 3 – Control Tower Frontend**: React dashboard for workflow visualization, failure impact inspection, and human approval/intervention.

---

## Technology Stack

- **Language**: Python 3.11+
- **Agent Orchestration**: LangChain & LangGraph
- **LLM Provider**: NVIDIA Nemotron API (`langchain-nvidia-ai-endpoints`)
- **Validation & Schemas**: Pydantic
- **HTTP Communication**: HTTPX (sync & async)
- **Configuration**: `python-dotenv`

---

## Project Structure

```text
.
├── agents/
│   ├── common/
│   │   ├── __init__.py
│   │   ├── __main__.py        # CLI entry point for live NVIDIA Nemotron connectivity verification
│   │   ├── base_agent.py      # Common BaseAgent interface, prompt/tool hooks, I/O models, lifecycle & cleanup
│   │   ├── config.py          # Environment/.env loading and AppConfig validation
│   │   ├── event_reporter.py  # Configurable sync/async HTTPX reporter with retries
│   │   └── llm.py             # Shared NVIDIA Nemotron LLM client & error handling via LangChain
│   ├── requirement_agent/     # 1. Requirement Analysis Agent (Implemented)
│   │   ├── __init__.py
│   │   ├── __main__.py        # Manual live-model verification entry point
│   │   ├── agent.py           # RequirementAnalysisAgent subclass of BaseAgent
│   │   ├── prompts.py         # Business-analyst system prompt and SRS user prompt builder
│   │   └── schemas.py         # Pydantic request and structured SRS output models
│   ├── planning_agent/        # 2. Project Planning Agent (Implemented)
│   │   ├── __init__.py
│   │   ├── __main__.py        # Manual live-model verification entry point
│   │   ├── agent.py           # ProjectPlanningAgent subclass of BaseAgent
│   │   ├── prompts.py         # Technical project manager prompt and SRS extractor
│   │   └── schemas.py         # Pydantic request/ProjectPlan models with DAG cycle validation
│   ├── architecture_agent/    # 3. Architecture Design Agent (Implemented)
│   │   ├── __init__.py
│   │   ├── __main__.py        # Manual live-model verification entry point
│   │   ├── agent.py           # ArchitectureDesignAgent subclass of BaseAgent
│   │   ├── prompts.py         # Software architect system prompt and SRS+Plan prompt builder
│   │   └── schemas.py         # Pydantic system, DB, API, tech stack, and Mermaid models
│   ├── uiux_agent/            # 4. UI/UX Design Agent (Phase 4)
│   ├── coding_agent/          # 5. Coding Agent (Phase 4)
│   ├── code_review_agent/     # 6. Code Review Agent (Phase 5)
│   ├── testing_agent/         # 7. Testing Agent (Phase 5)
│   ├── security_agent/        # 8. Security Agent (Phase 5)
│   ├── deployment_agent/      # 9. Deployment Agent (Phase 6)
│   └── monitoring_agent/      # 10. Monitoring & Maintenance Agent (Phase 6)
├── tests/
│   ├── __init__.py
│   ├── test_phase0.py                 # Mocked unit tests for Phase 0 foundation components
│   ├── test_phase1_communication.py   # Mocked sync/async communication, retry, and auth tests
│   ├── test_phase2_nemotron.py        # Mocked shared Nemotron caching, reuse, and config tests
│   ├── test_requirement_agent.py      # Mocked Requirement Analysis Agent & SRS tests
│   ├── test_planning_agent.py         # Mocked Project Planning Agent & DAG validation tests
│   ├── test_architecture_agent.py     # Mocked Architecture Design Agent, DB, API, & Mermaid tests
│   └── test_token_usage.py            # Mocked Nemotron token extraction & /api/v1/usage tests
├── .env.example
├── requirements.txt
└── README.md
```

---

## Revised Development Roadmap

- **Phase 0 – Common Agent Foundation**: **Completed**
- **Phase 1 – Agent Communication Integration**: **Implemented locally; live backend integration pending**
- **Phase 2 – Shared NVIDIA Nemotron Model Verification**: **Completed (mocked unit tests and live NVIDIA Nemotron API connectivity verified)**
- **Phase 3 – Requirement Analysis, Project Planning and Architecture Design Agents**: **Completed (Agents 1, 2, and 3 implemented and tested)**
- **Phase 4 – UI/UX Design and Coding Agents**: Pending
- **Phase 5 – Code Review, Testing and Security Agents**: Pending
- **Phase 6 – Deployment and Monitoring & Maintenance Agents**: Pending
- **Phase 7 – Backend Integration, System Testing and Final Validation**: Pending

---

## Setup Instructions

### 1. Create and Activate Virtual Environment (Python 3.11+)

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and set your credentials and Control Tower settings:

```powershell
Copy-Item .env.example .env
```

Key configuration variables:
- `NVIDIA_API_KEY`: Your NVIDIA Nemotron API key (never commit real keys).
- `NVIDIA_MODEL`: Shared Nemotron model identifier (default: `nvidia/nemotron-3.5-bolt-e4b`).
- `NVIDIA_BASE_URL`: Optional custom NVIDIA-compatible endpoint override.
- `NVIDIA_TEMPERATURE`: Shared default sampling temperature (default: `0.2`).
- `NVIDIA_MAX_TOKENS`: Shared default max completion tokens (default: `2048`).
- `CONTROL_TOWER_BASE_URL`: Base URL of the Control Tower backend (for example `http://127.0.0.1:8000`).
- `CONTROL_TOWER_EVENTS_PATH`: Configurable endpoint path (update once Team Member 2 finalizes the backend route).
- `CONTROL_TOWER_USAGE_PATH`: Token usage endpoint path (default: `/api/v1/usage`).
- `CONTROL_TOWER_TIMEOUT_SECONDS`: HTTP request timeout in seconds (default: `10.0`).
- `CONTROL_TOWER_EVENTS_ENABLED`: Set to `true` or `false` to toggle outgoing HTTP event reporting.
- `CONTROL_TOWER_USAGE_ENABLED`: Optional `true`/`false` toggle for token usage reporting (defaults to `CONTROL_TOWER_EVENTS_ENABLED` when unset).
- `CONTROL_TOWER_MAX_RETRIES`: Maximum retry attempts for transient network or HTTP `5xx` failures (default: `3`).
- `CONTROL_TOWER_RETRY_DELAY_SECONDS`: Delay in seconds between retry attempts (default: `0.5`).
- `CONTROL_TOWER_API_KEY`: Optional API key/token for Control Tower authentication.
- `CONTROL_TOWER_AUTH_HEADER`: Header name used when `CONTROL_TOWER_API_KEY` is set (default in `.env.example`: `X-API-Key`).
- `CONTROL_TOWER_AUTH_SCHEME`: Optional auth scheme prefix (leave blank for `X-API-Key`).

---

## Requirement Analysis Agent (Agent 1)

`RequirementAnalysisAgent` (`agents/requirement_agent/`) analyzes a client's project description using the shared NVIDIA Nemotron client and produces a validated, structured Software Requirements Specification (SRS).

### Responsibilities
- Understand client project descriptions and extract project objectives, stakeholders/roles, functional requirements (`FR-*`), non-functional requirements (`NFR-*`), system constraints, assumptions, risks (`RSK-*`), and measurable acceptance criteria (`AC-*`).
- Distinguish client-provided facts from assumptions without inventing requirements.
- Identify missing, unclear, or conflicting requirements (`GAP-*`) and generate targeted clarification questions.

### Input Format (`AgentInput`)
Pass an `AgentInput` (or equivalent `dict`) whose `payload` matches `RequirementAnalysisRequest`:
- `project_description` (required, or `description` alias)
- Optional: `project_name`, `domain`, `target_users`, `constraints`, `additional_context`

### Output Structure (`AgentOutput`)
Returns `AgentOutput` with `status="completed"` (or `status="failed"` on invalid input or LLM/API errors) and `result["srs"]` validated against `SoftwareRequirementsSpecification`:
- `project_summary`, `project_objectives`, `stakeholders_and_roles`
- `functional_requirements`, `non_functional_requirements`
- `system_constraints`, `assumptions`, `project_risks`, `acceptance_criteria`
- `missing_or_unclear_requirements`, `clarification_questions`, `clarification_needed`

### Running the Agent & Tests
Run the Requirement Analysis Agent unit tests (mocked LLM, no live API calls):
```powershell
.\.venv\Scripts\python.exe -m unittest tests/test_requirement_agent.py -v
```

Run a manual live-model check (requires `NVIDIA_API_KEY` in `.env`):
```powershell
.\.venv\Scripts\python.exe -m agents.requirement_agent
```

---

## Project Planning Agent (Agent 2)

`ProjectPlanningAgent` (`agents/planning_agent/`) consumes the structured `SoftwareRequirementsSpecification` produced by Agent 1 and generates a validated project plan using the shared NVIDIA Nemotron client.

### Responsibilities
- Breaks down SRS objectives, functional requirements, non-functional requirements, constraints, assumptions, risks, and acceptance criteria into prioritized tasks (`critical`, `high`, `medium`, `low`) and subtasks (`TASK-*`, `SUB-*`).
- Maps prerequisite dependencies (`finish_to_start`) while rejecting self-dependencies, unknown task references, duplicate IDs, and circular dependencies.
- Produces relative duration estimates and timeline assumptions without fabricating calendar dates or team headcounts, along with milestones (`MS-*`), resource suggestions, and planning risks (`PRSK-*`).

### Input Format (`AgentInput`)
Pass an `AgentInput` (or `dict`) whose `payload` is either `{"srs": <SoftwareRequirementsSpecification or dict>}` or the SRS dictionary directly.

### Output Structure (`AgentOutput`)
Returns `AgentOutput` with `status="completed"` (or `status="failed"` on invalid input, validation errors, or LLM/API errors) and `result["project_plan"]` validated against `ProjectPlan`:
- `project_summary`, `tasks`, `dependencies`, `milestones`
- `resource_suggestions`, `estimated_timeline`, `planning_risks`, `assumptions`

### Running the Agent & Tests
Run the Project Planning Agent unit tests (mocked LLM, no live API calls):
```powershell
.\.venv\Scripts\python.exe -m unittest tests/test_planning_agent.py -v
```

Run a manual live-model check (requires `NVIDIA_API_KEY` in `.env`):
```powershell
.\.venv\Scripts\python.exe -m agents.planning_agent
```

---

## Architecture Design Agent (Agent 3)

`ArchitectureDesignAgent` (`agents/architecture_agent/`) consumes Agent 1's structured `SoftwareRequirementsSpecification` and Agent 2's structured `ProjectPlan` to design a complete, validated system architecture using the shared NVIDIA Nemotron client.

### Responsibilities
- Designs system architecture style, components (`COMP-*`), component interactions, and external integrations.
- Produces relational/logical `database_design` (tables, columns, primary/foreign keys, relationships, indexes) validated for unique names and referential integrity.
- Produces `api_design` (REST endpoints, HTTP methods, `/`-prefixed paths, parameters, request bodies, success responses, error responses, authentication strategy).
- Recommends `technology_stack` with justifications while respecting client-specified constraints (`client_specified`, `recommended`, `assumption`).
- Generates editable Mermaid diagrams (`system_architecture`, `component_interaction`, `database_er`) and records `technical_decisions`, `security_considerations`, `scalability_considerations`, `reliability_considerations`, `architecture_risks`, and `assumptions`.

### Input Format (`AgentInput`)
Pass an `AgentInput` (or `dict`) whose `payload` contains:
- `srs`: `SoftwareRequirementsSpecification` model or compatible dictionary
- `project_plan`: `ProjectPlan` model or compatible dictionary (or `plan` alias)

### Output Structure (`AgentOutput`)
Returns `AgentOutput` with `status="completed"` (or `status="failed"` on invalid/incompatible input, schema validation errors, or LLM/API errors) and `result["architecture_design"]` validated against `ArchitectureDesign`.

### Running the Agent & Tests
Run the Architecture Design Agent unit tests (mocked LLM, no live API calls):
```powershell
.\.venv\Scripts\python.exe -m unittest tests/test_architecture_agent.py -v
```

Run a manual live-model check (requires `NVIDIA_API_KEY` in `.env`):
```powershell
.\.venv\Scripts\python.exe -m agents.architecture_agent
```

---

## Running Unit Tests

All automated unit tests use Python's built-in `unittest`, `unittest.mock`, and `httpx.MockTransport` and do **not** require a live NVIDIA API key or running Control Tower backend:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Live NVIDIA Nemotron Connectivity Verification

Once you have copied `.env.example` to `.env` and set a valid `NVIDIA_API_KEY`:

1. Open `.env` and replace `your_nvidia_api_key_here` with your NVIDIA API key (`NVIDIA_API_KEY=...`).
2. Keep `NVIDIA_MODEL` set to the shared model (default: `nvidia/nemotron-3.5-bolt-e4b`).
3. Run the live connectivity verification helper:

```powershell
.\.venv\Scripts\python.exe -m agents.common
```

If `NVIDIA_API_KEY` is missing, empty, or left as the placeholder value, the command exits cleanly with a configuration prompt without making any API call.
