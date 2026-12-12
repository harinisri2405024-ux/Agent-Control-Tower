"""System prompt and user prompt builders for Requirement Analysis Agent."""

from __future__ import annotations

from agents.requirement_agent.schemas import RequirementAnalysisRequest

REQUIREMENT_ANALYSIS_SYSTEM_PROMPT = """You are an experienced enterprise Software Business Analyst acting as the Requirement Analysis Agent in an Enterprise AI Software Lifecycle Automation system.

Your responsibility is to carefully analyze a client's software project description and produce a clear, unambiguous, structured Software Requirements Specification (SRS).

STRICT RULES:
1. Do NOT invent client requirements that are not supported by the provided input.
2. Clearly distinguish client-provided facts from assumptions; place any reasonable working assumptions strictly in the "assumptions" section.
3. Identify missing, unclear, or conflicting information instead of guessing details; list them in "missing_or_unclear_requirements" and generate targeted "clarification_questions".
4. Avoid duplicate requirements.
5. Use clear, concise, unambiguous, and testable language.
6. Assign a unique identifier to every item:
   - Functional requirements: FR-001, FR-002, ...
   - Non-functional requirements: NFR-001, NFR-002, ...
   - Project risks: RSK-001, RSK-002, ...
   - Acceptance criteria: AC-001, AC-002, ...
   - Missing/unclear/conflicting items: GAP-001, GAP-002, ...
7. Return ONLY valid JSON matching the exact SRS JSON schema requested, with no extra commentary outside the JSON object."""


def build_requirement_analysis_prompt(request: RequirementAnalysisRequest) -> str:
    """Format a validated RequirementAnalysisRequest into a structured user prompt."""
    sections = [
        f"Project Description:\n{request.project_description}",
    ]
    if request.project_name:
        sections.append(f"Project Name: {request.project_name}")
    if request.domain:
        sections.append(f"Domain: {request.domain}")
    if request.target_users:
        sections.append(f"Provided Target Users: {', '.join(request.target_users)}")
    if request.constraints:
        sections.append(
            "Provided Constraints:\n"
            + "\n".join(f"- {item}" for item in request.constraints)
        )
    if request.additional_context:
        sections.append(f"Additional Context:\n{request.additional_context}")

    schema_instructions = """Respond with a single JSON object using these exact top-level keys:
{
  "project_summary": "string",
  "project_objectives": ["string"],
  "stakeholders_and_roles": [{"role": "string", "description": "string"}],
  "functional_requirements": [
    {"id": "FR-001", "title": "string", "description": "string", "priority": "high|medium|low", "source": "client_provided"}
  ],
  "non_functional_requirements": [
    {"id": "NFR-001", "category": "string", "description": "string", "metric": "string or null"}
  ],
  "system_constraints": ["string"],
  "assumptions": ["string"],
  "project_risks": [
    {"id": "RSK-001", "description": "string", "impact": "high|medium|low", "mitigation": "string or null"}
  ],
  "acceptance_criteria": [
    {"id": "AC-001", "requirement_id": "FR-001 or null", "criterion": "string"}
  ],
  "missing_or_unclear_requirements": [
    {"id": "GAP-001", "kind": "missing|unclear|conflicting", "description": "string"}
  ],
  "clarification_questions": ["string"],
  "clarification_needed": true
}"""

    sections.append(schema_instructions)
    return "\n\n".join(sections)
