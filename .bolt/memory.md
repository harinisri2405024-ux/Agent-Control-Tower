# Project memory

## Product intent & audience

- Project: **Agent-Control-Tower** — a multi-agent orchestration dashboard (per README of imported GitHub repo).
- User plans to work exclusively on an existing "frontend branch" and is cautious about repo modifications (approval-first workflow).

## Brand personality & voice

- No explicit brand direction yet; inferred orientation: technical dashboard / developer-facing tooling.

## Visual design & UX direction

- No existing UI to infer from — repository contains no frontend code, styles, or components.

## Decisions, constraints & rationale

- Analysis-only turn: no files were created, modified, or deleted; user requires approval before changes.
- Constraint from user: no new branches, no changes to main — though currently moot (see repo state).
- Repository state verified: **not a git repository** in the workspace; no Git history arrived with the import. No `package.json`, no dependencies (lockfile empty), no frontend folder (`src/`, `app/`, etc.), no components. Only `README.md`, `.gitignore` (ignores `node_modules/`, `.env`, Vite timestamps), and an empty `package-lock.json`.
- If a frontend branch is required, the repo must be re-imported or restored with its Git history first.
- Authentication-related: `.gitignore` excludes `.env` — keep secrets out of committed files if the project is scaffolded here.

## Open questions & assumptions

- Did the GitHub import fail to bring the full codebase, or is the upstream repo genuinely near-empty?
- Should the dashboard be built from scratch here if the expected code doesn't materialize? If so, what stack (README + Vite-oriented `.gitignore` hints at Vite, but nothing is installed)?
- Await user decision before any writes or scaffolding.