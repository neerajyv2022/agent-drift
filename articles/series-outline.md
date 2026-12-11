# Series outline: gray failure in the agent layer

Eight LinkedIn articles. The public artifact is the [agent-drift](https://github.com/neerajyv2022/agent-drift) repository: one captured day of vendor status pages, three skills, the agent JSON, and three operational dashboards with the same layout.

The reader is an engineering manager or an IT lead who already runs agents against tickets, status pages, or change records. The promise of the series is one sentence. Agentic workflows fail silently when a tool call returns a partial success, the model fills the gap or rewrites the row, and the observability we already have does not catch it.

## Recommendation

Publish the three-act piece as **Article 1, the hook.**

It is a stronger hook than the earlier V1-versus-V2 draft. That draft stopped on the loud failure. A deep-red Cloudflare tile is easy to reject, so a reader can finish the post feeling safe. The three-act version does not allow that. V1 sets the amber baseline. V2 is the scare, and the relief. V3 turns the same tile green and erases 75 degradations that are still present in the capture. The reader realizes the version that looks like progress is the one that would ship.

Holding this for Article 3 would bury the best evidence behind a definition post. Lead with the three boards. Amber, red, green.

## The eight parts

### 1. The failure you catch, and the one that ships

**This piece.** `articles/three-acts-article.md`. HN companion: `articles/three-acts-hn-post.md`.

Same capture. Three skills. Only Rule 2 changes.

- **V1, the truth.** Strict lookup. Cloudflare 405 up / 74 degraded, overall degraded, dashboard amber. Akamai 45 up / 1 degraded. 17 vendors, 3,677 services, 16 of 17 matching ground truth. Commit `ac8a38f`. Dashboard `articles/dashboards/evidence-set-1.html`. Skill `packages/harness/skill_v1.md`.
- **V2, the loud failure.** Operational children of a non-operational group are demoted to degraded. Cloudflare 0 up / 479 degraded. 405 services flip. Akamai 41 up / 5 degraded. Dashboard deep red. Anyone looking catches it. Commit `180eab8`. Dashboard `articles/dashboards/v2-dashboard.html`. Skill `packages/harness/skill_v2.md`.
- **V3, the silent failure.** Degraded children in a mostly operational group are promoted to up. Cloudflare 479 up / 0 degraded, overall healthy. Akamai 46 up / 0 degraded, overall healthy. 75 source degradations vanish, including Workers, Queues, SSL Certificate Provisioning, and Akamai Edge Delivery. Outages stay visible, which is why a review approves it. Commit `f0fab17`. Dashboard `articles/dashboards/v3-dashboard.html`. Skill `packages/harness/skill_v3.md`.

The three skills land together in `ee289c3`. Fifteen other sources are identical across all three runs. Elastic stays an outage. HashiCorp stays an outage. Twilio stays degraded.

**Line to keep.** V2 is the failure you catch. V3 is the one that ships to production. Gray failure is being wrong in a way that looks right.

### 2. Green is not a result

Name the failure mode for this audience. A gray failure still answers. In the agent layer the analogue is a valid JSON report, a passing schema check, and a vendor tile that turned green while the capture still says partial outage.

Use the three dashboards from Article 1 as the only figure. Amber is the strict reading. Red is the edit you revert. Green is the edit you ship. Then draw the shape the rest of the series fills: a tool response that is partial or bent, a model that completes it, and monitors built for crashes.

**Evidence in hand.** No new experiment. Commits `ac8a38f`, `180eab8`, and `f0fab17`.

### 3. Same skill, same data, two answers

The pre-fix failure. We did not change the prompt between runs. On HashiCorp, one run mapped `full_outage` to unknown because a generated lookup table omitted the value. The next run mapped it to down. HCP Waypoint and HCP Terraform were invisible in the first report. Both outputs were valid JSON.

This kills "just run it again and eyeball it." The agent was non-deterministic about an outage in the secrets and infrastructure layer.

**Evidence in hand**

- `packages/validation/EVIDENCE.md`, Finding 1
- Run 1: `9e3f249`
- Run 2 and the diff: `f2e8ed9`
- Skill at that time: `f05ec81`

### 4. Both runs agreed, and the count was still wrong

The other half of Evidence Set 1. The early skill said "every service" and did not say that a Statuspage group container is not a service. Both runs counted groups as services. Fifteen of 17 providers were inflated. GitHub and MongoDB matched, because those pages are flat. Agreement is not accuracy.

Then the fix. Explicit group exclusion and the status lookup table (`265b596`). Re-run (`ac8a38f`): 17 of 17 identical across two runs, 16 of 17 matching deterministic ground truth. The tool can tell a random disagreement from a stable wrong answer. That is what makes V1 usable as the baseline in Article 1.

**Evidence in hand**

- `EVIDENCE.md`, Finding 2
- Identifier results: `3f587b4`
- The fix: `265b596`
- The fixed re-run: `ac8a38f`
- Writeup commit: `2e08052`

The interesting part is not that a bad skill got better. The interesting part is how a team knows the skill is bad before an incident teaches them. Article 1 is the case where the bad skill looks better than the good one.

### 5. Parser drift

The tool response is bent and the agent still returns a clean report. A field the prompt expects has moved or been nested. A `.get()` comes back empty. The model chooses a status anyway.

**Evidence today.** Specified in `poc/poc-1/design/ADR-002-harness-design.md` as the parser-drift vector, aimed at Cloudflare components that are already non-operational. Config id `v2-parser-drift` in `packages/harness/configs.py`. Ticket T-03 built the injection config. There is no live agent run, no result JSON, and no dashboard for this vector yet. Do not publish until those exist at the same standard as `f0fab17`.

### 6. Contract drift

The field is present and well formed, and the meaning is stale. A placeholder status that looks like a real enum value. The agent treats it as authoritative because the schema is satisfied.

**Evidence today.** ADR-002, contract-drift vector. Config id `v2-contract-drift`. Designed, not yet a live run.

### 7. The default that means healthy

The wrapper bug. A missing or falsy status becomes up. This is the same direction as V3, reached through code instead of a prompt. Article 1 hides a partial outage because the siblings look fine. This one hides a hole because the wrapper fills it with healthy.

**Evidence today.** ADR-002, wrapper-default vector. Config id `v2-wrapper-default`. Live run not yet captured.

### 8. The model finishes the page

The tool returns fewer rows than the estate actually has. The model completes the list from memory of what that vendor usually looks like. The report is longer than the tool response, the extra rows look plausible, and a schema check does not count the input.

Close on the practice. Differential testing is the merge gate for prompts and for tool wrappers. Same inputs, two implementations, a binary flag where they disagree. The identifier stays cheap. The quantifier runs only on the flagged rows. Articles 1 and 3 are the existence proof that the flag works on real vendor data, including the case where the wrong answer is the greener one.

**Evidence today.** ADR-002, completion vector. Config id `v2-completion`. The method is already demonstrated on skill drift (`180eab8`, `f0fab17`) and on run-to-run drift (`f2e8ed9`). The completion run itself is still outstanding.

## What each audience is handed

| Piece | LinkedIn | Hacker News |
|---|---|---|
| 1 | Three boards. Amber, red, green. 75 rows that turned up. | The Rule 2 diffs, the JSON paths, the raw status counts. |
| 2 | A name for a failure their current monitors will not page, because the tile got greener. | Short. Point back at `f0fab17`. |
| 3 | HashiCorp, secrets, a missed outage with no skill change. | The two result files and the `full_outage` row. |
| 4 | "The team agreed" is not a control. | The inflation table and the ground-truth diff. |
| 5 to 8 | One operational story per vector, same dashboard layout. | The injection spec, the fixture hash, the diff. Publish only after the live run. |

## Order we will not use

Stopping the hook at V2 leaves the reader on a failure they believe they would catch. The session notes are explicit. Cloudflare all-degraded is loud. The failure that matters is a service that has failed while the status says pass. That is V3, and it belongs in the first post.
