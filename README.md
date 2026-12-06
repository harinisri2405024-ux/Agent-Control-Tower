# Agent-Control-Tower
Multi-Agent Orchestration Dashboard

# 🛰️ Agent Control Tower

**A central dashboard and management system to monitor, control, and recover a team of 10 AI agents that build software together.**

---

## 📌 What is this project?

Imagine an airport. Many planes (agents) fly at the same time, and the **control tower** watches all of them, tells them what to do, and handles emergencies.

**Agent Control Tower** does the same for AI agents. We have 10 specialized AI agents that work together like a software company (requirements → planning → design → coding → testing → deployment → monitoring). The Control Tower:

- 👀 **Watches** every agent in real time
- 🛑 **Controls** them (pause, resume, retry, approve, reject)
- 🚨 **Detects** failures
- 🔗 **Shows the impact** of a failure on other agents
- 🛠️ **Suggests how to recover**
- 💰 **Tracks AI cost** (tokens and money)

---

## ✨ Key Features

| Feature | What it does |
|---|---|
| Agent Registry | Keeps a list of all agents, their status, and last heartbeat |
| Task Management | Creates, assigns, and tracks tasks and execution time |
| Log Management | Collects structured logs from all agents in one place |
| Cost Tracking | Tracks model, tokens, requests, and estimated cost per agent |
| Failure Detection | Finds errors, timeouts, missing heartbeats, and repeated failures |
| Dependency Analysis | Finds which agents and tasks are affected by a failure |
| Recovery Engine | Suggests the next action after a failure |
| Human-in-the-Loop | Lets an admin pause, resume, retry, cancel, approve, or reject |
| Live Dashboard | React dashboard with real-time updates |

---

## 💡 Our 3 Main Innovations

1. **Cross-Agent Impact Analysis**
   When one agent fails, we use a dependency graph (NetworkX) to find every downstream task that is blocked or affected. We separate *direct* and *indirect* effects, and *mandatory* and *optional* dependencies.

2. **Intelligent Recovery Suggestions**
   The system reads the error, checks the failure type, and recommends an action (for example: retry, send a report back to the Coding Agent, or block deployment). It starts with rules and can later use an LLM.

3. **Workflow-Level Control**
   Instead of managing one agent at a time, we manage the **whole project workflow**: track progress, pause dependent tasks, ask for human approval at key stages, and resume after approval.

---

## 🏗️ How It Works

```mermaid
flowchart LR
    A[10 AI Agents] -->|events via adapters| B[FastAPI Backend]
    B --> C[(PostgreSQL)]
    B --> D[Dependency Engine]
    B --> E[Recovery Engine]
    B -->|WebSockets| F[React Dashboard]
    F -->|admin controls| B
    B -->|pause / resume / retry| A
```

### The Agent Pipeline

```mermaid
flowchart LR
    R[Requirement] --> P[Planning] --> AR[Architecture]
    AR --> U[UI/UX]
    AR --> C[Coding]
    U --> C
    C --> CR[Code Review] --> T[Testing]
    CR --> S[Security]
    T --> D[Deployment]
    S --> D
    D --> M[Monitoring]
```

---

## 🤖 The 10 Agents

| # | Agent | Input | Output | Main Tools |
|---|---|---|---|---|
| 1 | Requirement Analysis | Client requirements | SRS document | LangChain, Pandas, python-docx |
| 2 | Project Planning | Approved SRS | Timeline and task allocation | LangGraph, OR-Tools, Jira API |
| 3 | Architecture Design | SRS and constraints | Architecture diagram, DB design, API specs | Mermaid.js, dbdiagram.io |
| 4 | UI/UX Design | SRS and architecture | UI designs, frontend specs | Figma, React, Tailwind CSS |
| 5 | Coding | Architecture and UI specs | Source code in Git | LangChain, GitHub API |
| 6 | Code Review | Source code | Review report | SonarQube, Pylint, ESLint |
| 7 | Testing | Code and requirements | Test results | PyTest, Playwright, Selenium, Allure |
| 8 | Security | Code, dependencies, app | Vulnerability report | OWASP ZAP, Trivy, Bandit, Semgrep |
| 9 | Deployment | Verified application | Deployed app | Docker, GitHub Actions, Terraform |
| 10 | Monitoring & Maintenance | Deployed app | Health reports and alerts | Prometheus, Grafana, ELK, Sentry |

> Every agent has the same 4 parts: **Input handler → Task execution logic → Output generator → Control Tower event reporter.**

---

## 📨 Common Agent Event Format

All agents report to the Control Tower in the same format:

```json
{
  "agent_id": "coding_agent",
  "task_id": "TASK_005",
  "workflow_id": "PROJECT_001",
  "status": "running",
  "timestamp": "2026-12-06T10:30:00Z",
  "event_type": "task_started",
  "message": "Code generation started",
  "error": null,
  "dependencies": ["architecture_agent", "uiux_agent"]
}
```

### Agent States

| Status | Meaning |
|---|---|
| Idle | Waiting for a task |
| Running | Executing a task |
| Completed | Task finished successfully |
| Failed | Task hit an error |
| Paused | Stopped by an administrator |
| Waiting Approval | Needs human approval |

Retries, timeouts, and cancellations are tracked separately as task events.

Framework adapters (LangChain, LangGraph, AutoGen, custom Python) convert their own events into this common format.

---

## 📁 Project Structure

```
agent-control-tower/
│
├── agents/
│   ├── requirement_agent/
│   ├── planning_agent/
│   ├── architecture_agent/
│   ├── uiux_agent/
│   ├── coding_agent/
│   ├── code_review_agent/
│   ├── testing_agent/
│   ├── security_agent/
│   ├── deployment_agent/
│   └── monitoring_agent/
│
├── control_tower/
│   ├── backend/             # FastAPI app
│   ├── frontend/            # React dashboard
│   ├── monitoring/
│   ├── dependency_engine/   # NetworkX graph analysis
│   └── recovery_engine/     # Rule-based recovery
│
├── shared/
│   ├── schemas/             # Pydantic models
│   ├── communication/       # Adapters and event sender
│   └── utilities/
│
├── database/
├── tests/
├── docker/
└── README.md
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React.js, Vite, Tailwind CSS, Recharts, React Flow, Lucide React, Axios |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Database | PostgreSQL |
| AI Agents | LangChain, LangGraph |
| AI Model | NVIDIA Nemotron or OpenAI (any supported LLM) |
| Monitoring | OpenTelemetry |
| Dependency Analysis | NetworkX |
| Real-time Updates | WebSockets |
| Deployment | Docker |
| Version Control | Git + GitHub |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Node.js and npm
- PostgreSQL
- Git
- Docker Desktop (optional at first)
- An LLM API key (OpenAI or NVIDIA)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/agent-control-tower.git
cd agent-control-tower
```

### 2. Set up the backend

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install fastapi uvicorn sqlalchemy psycopg2-binary pydantic \
  langchain langgraph openai opentelemetry-api opentelemetry-sdk \
  networkx python-dotenv httpx websockets
```

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/agent_control_tower
OPENAI_API_KEY=your_key_here
# or
NVIDIA_API_KEY=your_key_here
```

Run the server:

```bash
uvicorn control_tower.backend.main:app --reload
```

API docs will be available at `http://localhost:8000/docs`.

### 3. Set up the frontend

Create the React app with Vite and Tailwind CSS inside `control_tower/frontend/`, then install:

```bash
cd control_tower/frontend
npm install axios recharts reactflow lucide-react
npm run dev
```

> ℹ️ Entry points and paths above may change as the project grows. Update them to match your code.

---

## 🔌 Backend API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/agents` | Get all agents |
| GET | `/agents/{id}` | Get agent details |
| GET | `/tasks` | Get all tasks |
| GET | `/logs` | Retrieve logs |
| GET | `/workflows` | View workflows |
| GET | `/dependencies` | View dependency graph |
| GET | `/costs` | View AI costs |
| POST | `/agents/{id}/pause` | Pause an agent |
| POST | `/agents/{id}/resume` | Resume an agent |
| POST | `/tasks/{id}/approve` | Approve a task |
| POST | `/tasks/{id}/retry` | Retry a task |

Control actions (pause, resume, cancel, retry, approve, reject) must trigger **real agent execution controls**, not just change the status on the dashboard.

---

## 🗄️ Database Tables

| Table | Stores |
|---|---|
| `agents` | Agent details and current status |
| `workflows` | Client projects and workflow info |
| `tasks` | Tasks assigned to agents |
| `dependencies` | Relationships between tasks and agents |
| `agent_events` | Agent activities and status changes |
| `logs` | Error and execution logs |
| `model_usage` | Token usage and estimated cost |
| `approvals` | Human approval requests |
| `recovery_actions` | Suggested and executed recovery actions |

---

## 🛠️ Recovery Rules (Version 1)

| Failure | Suggested Action |
|---|---|
| Coding Agent error | Retry or request code correction |
| Testing failure | Send failure report to Coding Agent |
| Security vulnerability | Block deployment and request correction |
| Deployment failure | Check logs and retry after approval |
| Monitoring alert | Notify admin and create a maintenance task |

---

## 🖥️ Dashboard Pages

![Dashboard Screenshot](docs/images/dashboard.png)

1. **Main Dashboard** – total, running, completed, and failed agents
2. **Agent Monitoring** – status, current task, execution time, heartbeat
3. **Workflow Visualization** – agent dependency graph (React Flow)
4. **Logs & Activity** – real-time and historical logs
5. **Failure Analysis** – failed agents, affected tasks, recovery suggestions
6. **Cost Monitoring** – token usage and cost per agent
7. **Human Control** – pause, resume, retry, approve, reject

---

## 🗺️ Roadmap

- [ ] **Phase 1** – Agent communication layer (common event format, adapters, FastAPI intake)
- [ ] **Phase 2** – Build the 10 AI agents (one by one)
- [ ] **Phase 3** – Control Tower backend (registry, tasks, logs, costs, failure detection, dependency and recovery engines, human control)
- [ ] **Phase 4** – React dashboard
- [ ] **Phase 5** – Three main innovations (impact analysis, recovery suggestions, workflow-level control)

---

## 👥 Team

| Member | Role | Responsibility |
|---|---|---|
| Team Member 1 | AI Agent Development | Build all 10 agents and send events to the backend |
| Team Member 2 | Control Tower Backend | FastAPI, database, dependency and recovery engines, integration |
| Team Member 3 | Frontend & Visualization | React dashboard, charts, workflow graph, admin controls |
| Team Member 4 | Integration and Testing | Responsible for integrating all modules and testing the complete system.


---

## 🤝 Contributing

1. Fork the repository
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License. Add a `LICENSE` file to the repo root.

---

## 🙏 Acknowledgements

LangChain, LangGraph, FastAPI, React, NetworkX, OpenTelemetry, and the open-source community.
