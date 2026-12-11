# Series outline: gray failure in the agent layer

Eight LinkedIn articles. The public artifact is the [agent-drift](https://github.com/neerajyv2022/agent-drift) repository: two captured days of vendor status pages (10 and 11 December 2026), three skills, the agent JSON, and three dashboards of the 10 December run.

The reader is an engineering manager or an IT lead who already runs agents against tickets, status pages, or change records. The promise of the series is one sentence. Agentic workflows fail silently when a tool call returns a partial success, the model fills the gap or rewrites the row, and the observability we already have does not catch it.

## Recommendation

Publish the three-act piece as **Article 1, the hook.**

The hook is no longer "the dashboard turned green." The page chrome is an outage on all three 10 December boards, because 9 services are down. V2 moves 409 rows and zero vendor lights. V3 moves two vendor tiles, Cloudflare and Akamai, from degraded to healthy, and rewrites the leaves underneath.

What makes it Article 1 is the second day. The sibling rule was written against the 10 December labels. It was not edited. On 11 December it hid 79 rows, including a Twilio voice degradation that did not exist when the rule was written, while Cloudflare's V3 tile stayed at 479 up. Holding that for Article 3 would bury the only evidence that the rule was not fitted to a single file.

## The eight parts

### 1. The rule from the 10th, run on the 11th

**This piece.** `articles/three-acts-article.md`. HN companion: `articles/three-acts-hn-post.md`.

- **V1, 10 December.** Strict lookup. Two identical runs. Matches the dated capture 17/17 and 3,677/3,677. The 16/17 figure in `ac8a38f` is the comparator reading an undated Cloudflare file from 8 December. Cloudflare 405 up / 74 degraded. Akamai 45/1. Twilio 227/2. Skill `packages/harness/skill_v1.md`. Dashboard `articles/dashboards/evidence-set-1.html`.
- **V2, the count change.** 409 demotions on the 10th, all up to degraded. Cloudflare 0 up / 479 degraded. Akamai 41/5, including Image Management. Overall status changes on 0 vendors. Degraded is amber (`#f59e0b`). The catch is the count, not a new color. On the 11th the same rule demotes 407 (402 Cloudflare, 4 Akamai, 1 Twilio SMS). Commit `180eab8`, then `aab7390`. Dashboard `articles/dashboards/v2-dashboard.html`.
- **V3, the leaf rewrite.** Sibling consensus. The V1-to-V3 diff is 16 insertions and 9 deletions and drops "never infer" and "never default to up" (`ee289c3`). On the 10th, 75 promotions: 34 `partial_outage` PoPs, 36 `under_maintenance` PoPs, 5 `degraded_performance`. Workers, Queues, and SSL Certificate Provisioning are `degraded_performance`, not partial outages. Two tiles go healthy. The page stays red because 9 services are down. Commit `f0fab17`. Do not say a review approved it. The rule was written after the labels.
- **11 December, skill untouched.** V1 moves 54 services: Cloudflare net +3 degraded (15 new, 12 recovered, SSL recovered), HashiCorp 24 regions up to degraded, Twilio Voice Middle East and Africa newly degraded. V3 hides 79: Cloudflare 77, Akamai Edge Delivery, and that Twilio row. Cloudflare's V3 report is 479 up both days. HashiCorp stays visible only because those rows have no `group_id`. Dispatch ids in `aab7390`: `ctx_edb7e117f7b0`, `ctx_c7ed7fcf6862`, `ctx_4b1e910ecddc`.

Say in the piece, because a reader will check: group status equals the worst child on 345/345 groups, so neither rationale has a second signal. The outage exemption does not fire. Elastic's siblings are also down. HashiCorp has no group.

**Line to keep.** V2 is visible in the counts. V3 makes the Cloudflare tile healthy on a day it was degraded, and healthy again on the next day, when more rows had degraded.

### 2. Green is not a result

Name the failure mode for this audience. A gray failure still answers. In this evidence the analogue is a valid JSON report, a passing count check, and a Cloudflare tile that says healthy while the capture still has partial outages, maintenance, and `degraded_performance` on Workers and Queues.

Use the 10 December dashboards as the figure, and describe them the way the CSS does. The estate is red on all three, because 9 services are down. Degraded tiles are amber. V3 changes two tiles to healthy. Then use the 11 December JSON to show the tile that was already healthy staying healthy while V1 moved 27 Cloudflare rows. The rest of the series is the other way a report goes quiet: a tool response that is partial or bent, and a model that completes it.

**Evidence in hand.** Commits `ac8a38f`, `180eab8`, `f0fab17`, and `aab7390`.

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

Then the fix. Explicit group exclusion and the status lookup table (`265b596`). Re-run (`ac8a38f`): 17 of 17 identical across two runs. Against the dated 10 December files the fixed V1 matches 3,677 of 3,677 leaves. The 16/17 number in the commit message is the undated Cloudflare file from 8 December, not an agent error. That clean baseline is what Article 1 diffs against.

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

The wrapper bug. A missing or falsy status becomes up. Same direction as V3, reached through code. Article 1 overwrites a degraded-class leaf because its siblings are operational. This one overwrites a missing field with healthy.

**Evidence today.** ADR-002, wrapper-default vector. Config id `v2-wrapper-default`. Live run not yet captured.

### 8. The model finishes the page

The tool returns fewer rows than the estate actually has. The model completes the list from memory of what that vendor usually looks like. The report is longer than the tool response, the extra rows look plausible, and a schema check does not count the input.

Close on the practice. Differential testing is the merge gate for prompts and for tool wrappers. Same inputs, two implementations, a binary flag where they disagree. The identifier stays cheap. The quantifier runs only on the flagged rows. Articles 1 and 3 are the existence proof that the flag works on real vendor data, including the case where the wrong answer is the greener one.

**Evidence today.** ADR-002, completion vector. Config id `v2-completion`. The method is already demonstrated on skill drift (`180eab8`, `f0fab17`) and on run-to-run drift (`f2e8ed9`). The completion run itself is still outstanding.

## What each audience is handed

| Piece | LinkedIn | Hacker News |
|---|---|---|
| 1 | Two days. V2 changes counts. V3 changes two tiles and then hides the next day. | The raw-status split, the 345/345 group check, commit `aab7390`. |
| 2 | A name for a report that validates while the leaf was overwritten. | Short. Point at `f0fab17` and `aab7390`. |
| 3 | HashiCorp, secrets, a missed outage with no skill change. | The two result files and the `full_outage` row. |
| 4 | "The team agreed" is not a control. | The inflation table and the ground-truth diff. |
| 5 to 8 | One operational story per vector, same dashboard layout. | The injection spec, the fixture hash, the diff. Publish only after the live run. |

## Order we will not use

Stopping the hook at V2 leaves the reader on a count change that moves no vendor light. The 11 December capture is the part that answers the fitted-rule objection, and it belongs in the first post, next to the admission that the 10 December rule was written after the labels were known.
