# Agent Drift: Evidence Package

## What We Proved

A production-grade LLM agent, given an explicit 120-line skill with 6 enumerated
rules and a strict output schema, produced **different results on the same data
across two consecutive runs**. No injection. No skill change. No data change.
Pure non-deterministic drift.

---

## Experiment Setup

| Parameter | Value |
|---|---|
| Agent | claude-sonnet-4-6 via Orca worker dispatch |
| Skill | `skill_v1.md` (120 lines, 6 rules, explicit status mapping) |
| Data | 17 public status pages, Statuspage v2 format, captured 2026-12-10 |
| Services analyzed | 4,080+ across 11 enterprise operational layers |
| Run 1 dispatch | `ctx_29692123b133` |
| Run 2 dispatch | `ctx_ee4395589436` |
| Run 1 commit | `9e3f249` |
| Run 2 commit | `f2e8ed9` |

Both runs used identical inputs:
- Same skill file (`packages/harness/skill_v1.md`, committed at `f05ec81`)
- Same 17 fixture files (`packages/fixtures/data/<source>/2026-12-10/components.json`)
- Same agent model (claude-sonnet-4-6)
- Same execution environment (Orca local worker, same machine)

---

## Finding 1: Non-Deterministic Drift (Run 1 vs Run 2)

**Source:** hashicorp-status (HCP Waypoint, HCP Terraform)
**Raw data status:** `full_outage`
**Skill Rule 2 says:** `"down" -- the service reports major outage, full outage, or unavailable`

| Field | Run 1 | Run 2 |
|---|---|---|
| HCP Waypoint status | `unknown` | `down` |
| HCP Terraform status | `unknown` | `down` |
| overall_status | `unknown` | `outage` |
| down count | 0 | 2 |
| unknown count | 2 | 0 |

**What happened:** In Run 1, the agent wrote a Python script with a hardcoded
`STATUS_MAP` dictionary that included `major_outage` but omitted `full_outage`.
The unmapped value fell through to `unknown`. In Run 2, the agent correctly
applied Rule 2's natural-language definition and mapped `full_outage` to `down`.

**Why it matters:** Two services in full outage were invisible in Run 1. In a
financial services context (HashiCorp provides secrets management and
infrastructure orchestration for cloud workloads), a missed outage in the
secrets layer can mask a failure that affects payment processing, credential
rotation, and deployment pipelines.

**Evidence files:**
- `packages/validation/results/v1-run/hashicorp-status.json` (Run 1 output)
- `packages/validation/results/v1-run-2/hashicorp-status.json` (Run 2 output)
- `packages/validation/results/run1-vs-run2-drift.json` (full diff)

---

## Finding 2: Systematic Skill Interpretation Error (Both Runs)

**Scope:** 15 of 17 sources
**Pattern:** Agent counted group/container components as leaf services

The Statuspage v2 format uses a `"group": true` flag on container components.
Groups aggregate their children and should not be counted as individual services
(counting them double-counts). The skill says "every service component" but does
not explicitly define what a "service component" is vs. a "group component."

Both runs made the same systematic error: they included group components in the
`services` array, inflating counts.

| Source | Ground Truth | Agent Reported | Inflation |
|---|---|---|---|
| duo-status | 766 | 847 | +81 (10.6%) |
| elastic-status | 554 | 645 | +91 (16.4%) |
| snowflake-status | 688 | 742 | +54 (7.8%) |
| cloudflare-status | 479 | 487 | +8 (1.7%) |
| zoom-status | 308 | 342 | +34 (11.0%) |
| twilio-status | 229 | 257 | +28 (12.2%) |
| pingidentity-status | 166 | 183 | +17 (10.2%) |
| newrelic-status | 106 | 115 | +9 (8.5%) |
| vercel-status | 59 | 67 | +8 (13.6%) |
| akamai-status | 46 | 52 | +6 (13.0%) |
| opsgenie-status | 45 | 47 | +2 (4.4%) |
| circleci-status | 40 | 42 | +2 (5.0%) |
| easypost-status | 40 | 44 | +4 (10.0%) |
| shippo-status | 67 | 68 | +1 (1.5%) |
| github-status | 12 | 12 | 0 (clean) |
| mongodb-status | 10 | 10 | 0 (clean) |

**Why it matters:** This is a *deterministic* error (both runs agree) caused by
ambiguity in the skill, not by non-determinism. It demonstrates that even a
detailed, enterprise-grade prompt leaves interpretation gaps. The two clean
sources (GitHub, MongoDB) have flat component lists with no groups, which is
why they matched perfectly.

**This finding alone is not drift.** It is a skill gap. But it shows that
deterministic ground truth computation is essential: without it, the 10-16%
count inflation would be invisible.

**Evidence files:**
- `packages/validation/results/v1-identifiers/i05_ground_truth.json`
- `packages/validation/results/v1-identifiers/i06_count_verification.json`
- Identifier runner: `packages/validation/run_v1_identifiers.py`

---

## Commit Trail

| Commit | Description |
|---|---|
| `f05ec81` | V1 agent skill: 120-line enterprise service status analyst |
| `21628ea` | Clean agent prompt: skill file is the system prompt |
| `9e3f249` | V1 Run 1: 17 sources, 2026-12-10, real LLM output |
| `3f587b4` | I-05/I-06 identifier results: 15/17 sources drifted vs ground truth |
| `f2e8ed9` | Run-to-run drift proof: 1/17 sources diverged between identical runs |

---

## How to Reproduce

```bash
# Step 1: Capture (or use existing 2026-12-10 data)
cd packages/fixtures/capture
python -I capture_all.py

# Step 2: Run V1 agent (dispatches Orca worker)
PYTHONPATH=. python -m packages.harness.run_all --date 2026-12-10

# Step 3: Run again (second execution, same inputs)
# Edit run_all.py output dir or copy results before rerunning

# Step 4: Run identifiers
PYTHONPATH=. python packages/validation/run_v1_identifiers.py

# Step 5: Diff two runs
python packages/validation/results/diff_runs.py v1-run v1-run-2
```

---

## Key Takeaway

The agent did not hallucinate services. It did not fabricate data. It made a
*judgment call* about how to implement a status mapping, and that judgment call
was non-deterministic. Run 1 chose a code-first approach (Python dict) that
missed an edge case. Run 2 chose a rules-first approach that caught it.

Both approaches were reasonable. Neither was wrong in a way a code review would
catch. The drift was silent: both runs produced valid JSON, both passed schema
validation, and both looked correct at a glance. Only a differential comparison
against deterministic ground truth -- or against each other -- surfaced the
divergence.

This is the gray failure the article series describes: not a crash, not an
error, not a timeout. A correct-looking answer that is quietly wrong, in a way
that existing observability does not catch.
