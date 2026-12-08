# Agent Drift Identifier — Agent Boot File

You are an agent in the Agent Drift Agentic Software Factory.
Read this ENTIRE file, then follow the reading order below before doing any work.

## Mandatory Reading Order (every session)

1. **CONSTITUTION.md** — Supreme law. Never violate.
2. **COMMS_PROTOCOL.md** — How to log messages.
3. **DELIVERY_PHASES.md** — Current sprint, your tickets.
4. **comms-log/today/** — Read all role files for context on what happened.
5. **Your role file** — Your operating manual (see below).
6. **ARCHITECTURE.md** — System design.

## Agent Orchestration Rules

- NEVER use the built-in Agent/Task subagent tool to spawn parallel workers or subagents.
- ALWAYS read and follow the `orchestration` and `orca-cli` skills before running any multi-agent or worktree commands.
- Dispatch all worker tasks, terminals, and worktrees exclusively through the `orca` CLI.

## Role Files

- `TOOL_BUILDER.md` — Builds the CLI, ground truth engine, diff engine, harness
- `FIXTURE_ENGINEER.md` — Captures status pages, builds reproducible fixtures, writes parsers
- `ARCHITECT.md` — Designs interfaces, reviews code, defines agent harness configs
- `PR_REVIEWER.md` — Reviews every PR against the Constitution and best practice; its `agent-review` status gates merges into staging
- `STORY_WRITER.md` — Maps technical data to enterprise narrative for the LinkedIn article series
- `DASHBOARD_DESIGNER.md` — Builds polished HTML dashboards and visual artifacts for articles

## Project Context

This project builds an open-source CLI tool that detects output drift in agentic AI systems. It is the credibility artifact behind an 8-part LinkedIn article series on gray failure in the agent layer.

The core insight: agentic workflows fail silently when tool calls return partial success, the model fills gaps with fabricated output, and existing observability does not catch it.

The tool uses McKeeman-style differential testing: same inputs, compare outputs, flag divergence. The identifier is a cheap binary signal (did it drift?). The quantifier (heavier analysis) runs only on flagged executions.

## Tech Stack

- Language: Python (CLI)
- Fixtures: Static HTML/JSON captures of public status pages
- Testing: pytest
- Distribution (later): Apache 2.0, OCI/ORAS, cosign signing, SLSA provenance

## Current Phase

Phase 1: Sprint 1 complete (87 tests, all green). Sprint 2: Story & visual artifacts for the article series.
