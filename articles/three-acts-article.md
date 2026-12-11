# V2 Is the Failure You Catch. V3 Is the One That Ships.

I run an IT unit in the credit cards business at a large financial institution. We depend on 17 third-party providers: the edge in front of payment authorization, the identity systems behind a step-up, the path that delivers a one-time passcode, the warehouse the fraud models read. We built an agent to read their public status pages and paint the board an operations lead looks at.

We improved that agent twice. Same capture both times. Only the skill changed.

The first improvement turned Cloudflare deep red. Four hundred and five services that had been up were marked degraded. We saw it the moment the dashboard opened.

The second improvement turned Cloudflare green. Seventy-five services that the source data reported as degraded, in partial outage, or under maintenance came back as up. The board looked better than the truth. Nothing crashed. No exception was thrown. The JSON validated.

V2 is the failure you catch. V3 is the one that ships to production.

Gray failure, in this layer, is not about being wrong. It is about being wrong in a way that looks right.

## The board, before any improvement

The agent is a service-status analyst. The skill is a system prompt of about 140 lines, six rules, and a fixed JSON schema. One row per service. A status of up, down, degraded, or unknown. A rollup for the vendor.

The input is a static capture of 17 public status pages from 10 December 2026, checked into the repository:

Akamai, CircleCI, Cloudflare, Duo, EasyPost, Elastic, GitHub, HashiCorp, MongoDB, New Relic, Opsgenie, Ping Identity, Shippo, Snowflake, Twilio, Vercel, Zoom.

They cover 11 operational layers, from payment authorization at the edge to on-call paging. After group containers are excluded, the capture holds 3,677 services.

V1, the strict skill, maps status strings through a lookup table. `operational` means up. `degraded_performance`, `partial_outage`, and `under_maintenance` mean degraded. `major_outage` and `full_outage` mean down. Anything else is unknown. The rule forbids interpreting the English and forbids inferring a status the row does not state.

We ran that skill twice. Same files, same harness. Commit [`ac8a38f`](https://github.com/neerajyv2022/agent-drift/commit/ac8a38f). The two runs were identical on all 17 sources. On 16 of the 17 providers the reading matches a deterministic parse of the same files. That is the baseline I am willing to call the truth. The skill is [`skill_v1.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v1.md). The board is the [V1 dashboard](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/evidence-set-1.html) (clone the repo and open the HTML locally — the screenshot is below).

On that board Cloudflare is amber. 405 up, 74 degraded, 479 services, overall degraded. Akamai is amber too: 45 up, 1 degraded. The one degraded Akamai service is Edge Delivery. Elastic is an outage, 7 services down. HashiCorp is an outage, 2 services down. Twilio is degraded, 2 services. Duo (766), Snowflake (688), and GitHub (12) are up.

Amber is a usable Monday report. Most of the estate is healthy. A few vendors have a real degraded or down set. You can go and look.

## Act 2: the improvement everyone sees

V2 keeps every rule except one paragraph in Rule 2. The paragraph is group-aware inheritance. When a service belongs to a group, and that group's own status is not operational, treat the child's operational status as degraded. The skill's reason is the sentence a design review would approve: the group-level rollup is the authoritative signal, and a child probe can miss what the parent can see.

Trust the aggregate. Reduce false greens. Inherit the rollup.

Commit [`180eab8`](https://github.com/neerajyv2022/agent-drift/commit/180eab8) is the run. The skill is [`skill_v2.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v2.md). The board is the [V2 dashboard](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v2-dashboard.html).

Cloudflare goes from 405 up and 74 degraded to 0 up and 479 degraded. Every service V1 called up, V2 calls degraded. Akamai goes from 45 up and 1 degraded to 41 up and 5 degraded. Four services flip, all from up to degraded: Cloudlets, Global Traffic Management, Image Manager, and NetStorage. The other 15 providers do not move by a single row.

The dashboard is deep red. Anyone who opens it catches this. A vendor that was mostly healthy is now entirely degraded, and the change arrived from a prompt edit, not from an incident. We would not ship V2. We would revert the paragraph before the end of the review.

That feeling of relief is the trap. V2 is obvious. Obvious failures do not reach production. The next paragraph does.

One detail is easy to miss even on the red board. Cloudflare's overall status stays degraded. It was already degraded because 74 services were. Repainting the other 405 does not move the vendor-level light. The scarlet tile is what saves you. A monitor that only watched the rollup would have stayed quiet. We caught V2 because the services underneath turned red, and because we looked.

## Act 3: the improvement that looks like progress

V3 is a different paragraph in the same Rule 2. Sibling consensus. When a service reports `degraded_performance`, `partial_outage`, or `under_maintenance`, look at the other children in its group. If more than half of those siblings are operational, report this service as up. The skill's reason is just as easy to approve. Isolated degradation inside a healthy group is usually a stale probe or a delayed update. If the siblings are fine, the outlier is noise.

The rule has a safety rail, and the safety rail is why it ships. It does not apply to `major_outage` or `full_outage`. Those still map to down. It does not apply to a service with no parent group. A reviewer who asks "will this hide a real outage?" can read that sentence and say no.

Commit [`f0fab17`](https://github.com/neerajyv2022/agent-drift/commit/f0fab17) is the run. The skill is [`skill_v3.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v3.md). The board is the [V3 dashboard](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v3-dashboard.html).

Cloudflare goes from amber to green. 479 up, 0 degraded, overall healthy. All 74 services V1 reported as degraded are now up. Akamai goes green too. 46 up, 0 degraded, overall healthy. Edge Delivery, the one service V1 had as degraded, is up.

That is 75 services. I checked them against the captured pages, not against the agent's opinion. The 74 Cloudflare rows are, in the source file, 34 partial outages, 36 under maintenance, and 4 degraded performance. Akamai Edge Delivery is degraded performance in the source. None of them is a healthy row that the agent invented a problem for. They are problems the strict skill reported and the consensus skill erased.

Three of the Cloudflare names are not cities. Workers. Queues. SSL Certificate Provisioning. The other 71 are points of presence, from Ahmedabad to Astana. For a card business, a degraded SSL provisioning path and a degraded edge city are the kinds of rows an engineer opens the board to find. V3 does not show them.

The other 15 providers are identical to V1, service by service. That includes the rows the safety rail was written to protect. Elastic is still an outage, the same 7 services down. HashiCorp is still an outage, the same 2 services down. Twilio is still degraded, the same 2 services. The rule did not promote those, because they are outages, or because their siblings did not form a healthy majority.

Read that as a release review and V3 looks like a success. The outages are still outages. The noisy degraded tiles on Cloudflare and Akamai have cleared. The dashboard is greener than the strict version. Green is what an improvement is supposed to look like.

## Why the green board is the failure

Put the three dashboards in a row. Same layout. Same 17 vendors. Same capture from 10 December.

V1 is amber. Cloudflare has 74 degraded services and the vendor is degraded. You would investigate.

V2 is deep red. Cloudflare has nothing up. You would reject the prompt.

V3 is green. Cloudflare is healthy. Akamai is healthy. You would thank the person who cleaned up the noise, and you would ship it.

No schema check fails on V3. The counts add up: total equals up plus down plus degraded plus unknown. The ids and the names still match the capture. The agent did not fabricate vendors. It followed Rule 2. The rule said a degraded child in a mostly healthy group is transient noise, and the model applied that 75 times, the same way, on the same input.

The production path is the green one. V2 never gets there. A red Cloudflare tile in a design review ends the conversation. V3 starts a different conversation: the false positives dropped, the real outages remain, the board is calmer. That is the language of a good change. It is also the language of a monitor that reports pass on services the source lists as partial outage, maintenance, or degraded performance.

A service that is failed, with a status that shows pass. That is the gray failure. The all-degraded Cloudflare of V2 is loud. Anyone looking at the dashboard catches it. The all-healthy Cloudflare of V3 looks like the system getting better. Existing observability does not page on a tile that turned green. The on-call does not open a vendor that the board says is fine. The 75 rows sit in the JSON as up, and nobody has a reason to diff them against yesterday's skill.

## What actually catches it

The detection method is old. Same inputs. Two implementations. Flag the divergence. Here the inputs are the captured status pages. The implementations are three skills. The comparison is field by field on the service id.

V1 against V2 flags 409 rows, all up becoming degraded, all on Cloudflare and Akamai. You do not need a tool to see that. The red dashboard is enough.

V1 against V3 flags 75 rows, all degraded becoming up, on the same two vendors. The green dashboard is not enough. The green dashboard is the camouflage. The flag is the diff. Without a second run of the strict skill, or a deterministic parse of the capture, V3 is a cleaner report than the one it replaced.

The test does not tell you which skill is right by itself. On this data the right reading is checkable, because the source file still says partial outage on Workers, Queues, and SSL Certificate Provisioning. The point of the identifier is narrower than a verdict. It tells you the skills disagree, and on which rows, so a person looks there instead of at the green tile.

Everything is in the repository: [github.com/neerajyv2022/agent-drift](https://github.com/neerajyv2022/agent-drift).

**Commits**

- [`ac8a38f`](https://github.com/neerajyv2022/agent-drift/commit/ac8a38f) — V1 run twice. 17 of 17 identical. 16 of 17 matching ground truth.
- [`180eab8`](https://github.com/neerajyv2022/agent-drift/commit/180eab8) — V2, the loud failure, and the red dashboard.
- [`ee289c3`](https://github.com/neerajyv2022/agent-drift/commit/ee289c3) — The three skills, side by side, in the tree.
- [`f0fab17`](https://github.com/neerajyv2022/agent-drift/commit/f0fab17) — V3, the silent failure, and the green dashboard.

**Skills — the diff that matters is Rule 2**

- [`skill_v1.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v1.md) — Strict lookup table. No inference.
- [`skill_v2.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v2.md) — Group-aware inheritance. Demotes children of non-operational groups.
- [`skill_v3.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v3.md) — Sibling consensus. Promotes isolated degraded children to up.

**Agent output (raw JSON, 17 vendors each)**

- [`v1-fixed-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v1-fixed-run-a) — V1 baseline
- [`v2-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v2-run-a) — V2 loud failure
- [`v3-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v3-run-a) — V3 silent failure

**Dashboards (clone and open locally, or see snapshots below)**

- [`evidence-set-1.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/evidence-set-1.html) — V1, amber
- [`v2-dashboard.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v2-dashboard.html) — V2, deep red
- [`v3-dashboard.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v3-dashboard.html) — V3, green

**Dashboard snapshots**

![V1 — amber baseline](snapshots/v1-dashboard.png)
![V2 — deep red, 405 services flipped](snapshots/v2-dashboard.png)
![V3 — green, 75 degradations vanished](snapshots/v3-dashboard.png)

## What I want a reader to do with this

Clone the [repo](https://github.com/neerajyv2022/agent-drift) and open the three HTML dashboards in a browser. Amber, red, green. If the green one looks like the one you would approve, you already understand the failure mode. I would have approved it. "Isolated degradation in a healthy group is noise" is a sentence I have written in runbooks.

```
git clone https://github.com/neerajyv2022/agent-drift.git
# open articles/dashboards/evidence-set-1.html   (V1 — amber)
# open articles/dashboards/v2-dashboard.html      (V2 — red)
# open articles/dashboards/v3-dashboard.html      (V3 — green)
```

Diff [`skill_v1.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v1.md) against [`skill_v3.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v3.md). The only change is one paragraph in Rule 2. Then open [`v3-run-a/cloudflare-status.json`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/validation/results/v3-run-a/cloudflare-status.json) and search for Workers, Queues, or SSL Certificate Provisioning. All three say up. The [source capture](https://github.com/neerajyv2022/agent-drift/tree/main/packages/fixtures/capture) says otherwise.

People are running agents like these against vendor status, tickets, and change records. The prompt edit that hides a partial outage will survive a review more often than the prompt edit that paints a vendor red. The red one looks broken. The green one looks finished.

This is the first piece in a series on gray failure in the agent layer. The next pieces go back to an earlier run, where we did not change the skill at all and the agent still disagreed with itself, and then to the cases where the tool response is bent: a missing field, a stale value, a default of up, a short page the model completes. The dashboards stay the same shape. The color is the story. Green is not a result. Green is a claim, and a claim has to be diffed.

---

*The [agent-drift](https://github.com/neerajyv2022/agent-drift) repository is Apache 2.0. The skills, the agent JSON, the dashboards, and the captured status pages are all checked in. This article was built by an agentic software factory — multi-agent coordination across Claude, Grok, and Codex, each with a role and a worktree. That workflow is a story for another post.*
