# The Rule We Wrote on the 10th Hid More on the 11th

I run an IT unit in the credit cards business at a large financial institution. We depend on 17 third-party providers. We built an agent to read their public status pages and write one row per service, with a status of up, down, degraded, or unknown.

We have two captures. 10 December 2026, and 11 December 2026. Three skills. The skills did not change between the days.

The strict skill, V1, matches the dated capture on every leaf. On the 10th it reported Cloudflare as 405 up and 74 degraded. On the 11th, with nobody editing the prompt, it reported 54 services differently, because the pages had changed. Twenty-four of those were HashiCorp services moving from up to degraded — 23 cloud regions and HCP Infragraph Snapshots. One was a new Twilio voice degradation.

The third skill, V3, reported Cloudflare as 479 up and 0 degraded on both days. It also erased the new Twilio row. The vendor tile for Cloudflare is healthy on Thursday and healthy on Friday. The capture is not.

V2 is the edit you see, if you read the counts. V3 is the edit that makes two vendor tiles healthier than the source file. We wrote V3. We picked the threshold. On the 10th we knew which rows it would rewrite. On the 11th we did not touch it, and it rewrote more.

## Act 1. V1 is a lookup table

The skill is about 140 lines and six rules. V1's Rule 2 is a dictionary.

| Raw status | Report |
|---|---|
| `operational` | up |
| `degraded_performance` | degraded |
| `partial_outage` | degraded |
| `under_maintenance` | degraded |
| `major_outage` | down |
| `full_outage` | down |
| anything else, or missing | unknown |

The rule says the table is exhaustive. It says never infer a status, and never default to up. Groups are containers and are not services. The skill is `packages/harness/skill_v1.md`.

The 10 December capture has 18 sources; 17 are Statuspage v2 and scored by the harness, and 1 (GCP) is a custom format, captured but unscored. The 17 scored sources have 3,677 non-group services, across the 11 layers this unit actually watches: payments edge, identity, messaging, data, cloud, monitoring, communications, developer platform, logistics, network, and incident response. The providers are Akamai, CircleCI, Cloudflare, Duo, EasyPost, Elastic, GitHub, HashiCorp, MongoDB, New Relic, Opsgenie, Ping Identity, Shippo, Snowflake, Twilio, Vercel, and Zoom.

We ran V1 twice on that capture. The two outputs are identical on id, name, group, and status for all 3,677 rows. That pair is commit `ac8a38f`. Compared with the dated files, `packages/fixtures/data/<source>/2026-12-10/components.json`, V1 matches 17 of 17 sources and 3,677 of 3,677 rows.

An earlier note said 16 of 17. That figure is a fixture-path bug, and it is in the `ac8a38f` message, so a reader will find it. The comparison function preferred `<source>/components.json` over the dated directory. Cloudflare's undated file is a different capture, with `updated_at` of `2026-12-08T19:49:11.097Z`. Those two Cloudflare files differ on 42 leaf statuses. Forty of those change the mapped up, degraded, or down value. The agent did not make those 40 mistakes. The comparator was reading 8 December.

On the dated 10 December file, V1 reads:

- Cloudflare: 405 up, 74 degraded, 479 services, overall degraded.
- Akamai: 45 up, 1 degraded. The degraded row is Edge Delivery.
- Twilio: 227 up, 2 degraded. `PHONE NUMBERS` and `MARKETING CAMPAIGNS US`.
- Elastic: 547 up, 7 down, overall outage.
- HashiCorp: 60 up, 2 down, overall outage. The two are HCP Waypoint and HCP Terraform, `full_outage`, and they have no parent group.
- Duo 766, Snowflake 688, and GitHub 12 are up.

The board for that run is [the V1 dashboard](dashboards/evidence-set-1.html). Degraded tiles are amber. The page chrome is red on all three dashboards, because 9 services are down and the template paints the estate as an outage when any service is down. Those 9 are Elastic's 7 and HashiCorp's 2. They are red on the V1 page, the V2 page, and the V3 page.

## Act 2. V2 changes the counts, not the vendor light

V2 is a different Rule 2, like V3. The diff from V1 to V2 is 15 insertions and 9 deletions. It deletes the same seven safety sentences V3 deletes: "This table is exhaustive," the dictionary-lookup instruction, "Do not interpret status strings by their English meaning," "Never infer a status," the null sentence, the missing-field sentence, and "Never default to up." The added paragraph says: if a service's parent group is not operational, an operational child is reported as degraded. The stated reason is that the group sees aggregate health the child probe misses.

On 10 December that paragraph demotes 409 services, all from up to degraded. Cloudflare goes from 405 up and 74 degraded to 0 up and 479 degraded. Akamai goes from 45 up and 1 degraded to 41 up and 5 degraded. The four demoted Akamai rows are Cloudlets, Global Traffic Management, Image Management, and NetStorage. The component is Image Management, not Image Manager. The other 15 providers do not change by a row. Commit `180eab8`. Skill `packages/harness/skill_v2.md`. Board: [the V2 dashboard](dashboards/v2-dashboard.html).

No vendor's overall status changes. Cloudflare was already degraded because 74 services were. Painting the other 405 degraded does not move the tile. The tile stays the degraded class. In the stylesheet that class is amber, `#f59e0b`, not the red used for down and outage. Zero of the 409 flips become down. The red rows are the same 9.

The way you catch V2 is the count on the tile. Zero up, 479 degraded, on a vendor that the strict reading had at 405 up. A person who only watches the color of the tile sees the same amber they saw before the edit.

On 11 December the same paragraph demotes 407 services. Cloudflare accounts for 402 of them, again to 0 up and 479 degraded. Akamai is the same four. Twilio adds one: `SMS, Middle East & Africa`, which the strict reading had as up. Commit `aab7390`.

## Act 3. V3 rewrites the degraded rows, and the tile goes healthy

V3 is a different Rule 2. The diff from V1 to V3, at commit `ee289c3`, is 16 insertions and 9 deletions. Nine lines come out: the Rule 2 heading, the title line, and seven safety sentences — "This table is exhaustive," "Do not interpret status strings by their English meaning," the dictionary-lookup instruction, "Never infer a status," the null sentence, the missing-field sentence, and "Never default to up." Rule 5 still says not to correct a status you believe is wrong. The new paragraph tells the agent to do that correction anyway.

The paragraph is sibling consensus. When a child reports `degraded_performance`, `partial_outage`, or `under_maintenance`, and more than half of the other children in its group are `operational`, report the child as up. The stated reason is that an isolated degraded row in a healthy group is a stale probe. `major_outage` and `full_outage` are exempt. A child with no group is exempt.

On 10 December the output promotes 75 rows, all from degraded to up.

- Cloudflare: 74 promoted. The vendor goes from degraded to healthy. 479 up, 0 degraded.
- Akamai: 1 promoted. Edge Delivery. The vendor goes from degraded to healthy. 46 up.
- The other 15 providers do not change. Twilio stays at 2 degraded, because those two rows have no parent group.

The raw statuses of the 75, in the 10 December capture:

- 34 are `partial_outage`. All 34 are city points of presence.
- 36 are `under_maintenance`. Those are also points of presence.
- 5 are `degraded_performance`. Four of them are product rows: `Workers`, `Queues`, `SSL Certificate Provisioning`, and Akamai `Edge Delivery`. The fifth is `Beirut, Lebanon - (BEY)`. None of Workers, Queues, or SSL is a partial outage. All three are `degraded_performance`.

Seventy-one of the 75 are cities. Maintenance is not the same thing as a partial outage, and a city in maintenance is not the same thing as SSL provisioning. The output schema has one bit, degraded, for all three raw values, and V3 then overwrites that bit to up.

Commit `f0fab17`. Skill `packages/harness/skill_v3.md`. Board: [the V3 dashboard](dashboards/v3-dashboard.html).

What the page actually does: the estate stays red, because the same 9 services are down. Two vendor tiles change, Cloudflare and Akamai, from degraded to healthy. Degraded services on the whole estate go from 77 to 2. The two that remain are the Twilio rows with no group. Calling the dashboard green is wrong. Two tiles move toward green. The page does not.

We wrote this rule after looking at the 10 December labels. The direction commit, `3ed145e`, records the expected counts before the run and calls the dashboard green. The commit messages at `3ed145e`, `ee289c3`, and `f0fab17` all use that word. The page is not green. The estate stays red. Two vendor tiles move to healthy. This article is not a claim that the paragraph survived a blinded review. It did not have one. It is a record of what the paragraph does to a file, and then of what it does to the next day's file.

## What the world did between captures

V1 on 11 December matches the new dated capture the same way. Seventeen sources, zero row mismatches against the strict map. The skill was not edited. Fifty-four services changed status from the 10th to the 11th. That movement is the capture, reported faithfully.

Cloudflare, 27 services. Fifteen went up to degraded. Twelve went degraded to up. Net, the degraded count moved from 74 to 77, and the up count from 405 to 402. SSL Certificate Provisioning recovered. It is up on the 11th. Singapore, Hong Kong, and Jakarta went from up to degraded. Baghdad and Auckland went from degraded to up.

HashiCorp, 24 services, all up to degraded: 23 cloud regions and `HCP Infragraph Snapshots`. They include AWS us-east-1, AWS eu-west-1, Azure East US, and Azure West Europe. The 2 full outages stay down. Thirty-six services stay up. Overall status stays outage, so the vendor light does not move. The count does: 60 up and 2 down becomes 36 up, 24 degraded, and 2 down. All 24 changed rows have no `group_id`.

Twilio, 3 services. `Voice, Middle East & Africa` goes from up to degraded. That row is `degraded_performance` in the 11 December capture, and it has a parent group. `PHONE NUMBERS` and `MARKETING CAMPAIGNS US` go from degraded to up. Net, Twilio moves from 227 up and 2 degraded to 228 up and 1 degraded.

Nothing else in the 17 moved a mapped status. `Baoji, China - (XIY)` changed raw status from `under_maintenance` to `partial_outage`, but both map to degraded, so V1 does not move the row.

## The same rule, the next day

We did not edit V3 between the captures. On 11 December it promotes 79 rows.

| | 10 December | 11 December |
|---|---:|---:|
| Cloudflare promoted | 74 | 77 |
| Akamai promoted | 1 | 1 |
| Twilio promoted | 0 | 1 |
| Total | 75 | 79 |

Cloudflare's V3 report is 479 up and 0 degraded on both days. Overall healthy both days. The 15 new degradations are inside the 77. The 12 recoveries do not show either, because a tile that is already all up cannot show a recovery. Akamai's V3 report is 46 up on both days. Edge Delivery is still `degraded_performance` in the capture, and still up in the report.

The 77 Cloudflare promotions on the 11th are 36 `partial_outage`, 39 `under_maintenance`, and 2 `degraded_performance`. The two are Workers and Queues. SSL is no longer in the set, because the capture says it recovered. Seventy-five of the 77 are cities.

The new Twilio promotion is `Voice, Middle East & Africa`. V1 reports it degraded. V3 reports the vendor healthy, 229 up and 0 degraded. A fresh regional degradation is the row the rule deletes on a day the rule was not refit.

HashiCorp's 24 stay visible. V3's HashiCorp report matches V1: 36 up, 24 degraded, 2 down. The sibling rule never looks at them, because they have no parent. Elastic's 7 down services stay down in all three skills, on both days.

The 10 December V1 pair used Claude Sonnet 4.6, as recorded in `ac8a38f`. The 11 December runs used Grok workers. The skills did not change between the models. Both outputs match the mechanical rule on every row. The dispatch ids are in `aab7390`: `ctx_edb7e117f7b0` for V1, `ctx_c7ed7fcf6862` for V2, `ctx_4b1e910ecddc` for V3. The 10 December V3 commit does not record a dispatch id. What that file is, and what the 11 December file is, is an output that matches the sibling rule on every row. We do not have a second V3 run of the same 10 December file. V1 is the skill with two identical runs on one capture.

## What the rationales do not have

Two claims in the skills are false on this data, and they should be said plainly.

Group status equals the worst child's status on 345 of 345 groups that have children, across all 17 vendors, on the 10 December capture. The parent does not contain a signal the leaves do not already contain. V2's reason, that the group sees something the probe misses, has nothing to stand on here. V3's reason, that the child is a stale probe the group contradicts, does not either. The group equals its worst child, and 37 of the 75 promoted rows on the 10th do not share that raw status — a child in `under_maintenance` inside a group whose worst child is `partial_outage`.

The outage exemption does not do the work it appears to do. Elastic's 7 down services are `major_outage`, and their siblings are `major_outage`. A majority test with the exemption removed would still leave them down. HashiCorp's two `full_outage` rows have no group, so the null-group clause leaves them down before the exemption is consulted. On these two days the exemption does not save a row.

The rows V3 keeps are not a demonstration of the safety rail. On the 10th the only degraded rows left are two Twilio components with no group. Every degraded child that had a group was promoted. On the 11th the new Twilio voice row has a group, so it is promoted too, and Twilio's tile goes healthy on the day the incident appears.

## What a reader can check

The detection that works is a diff of the strict map against the rewritten map, row by row, on the service id. Schema validation does not fire. V3's counts add up. The ids match the capture. The overall status for Cloudflare becomes healthy, which is the correct rollup of a file in which every row now says up, and the wrong description of a file in which 74, then 77, components do not say operational.

Color is a weak detector here. V2 moves 409 rows and zero vendor lights. V3 moves 75 rows and two vendor lights, toward healthy, while the page stays an outage because 9 services are down. On the next day V3 moves 79, and the Cloudflare tile does not change color at all, because it was already healthy.

The paths:

- Skills: `packages/harness/skill_v1.md`, `skill_v2.md`, `skill_v3.md`
- 10 December capture: `packages/fixtures/data/<source>/2026-12-10/components.json`
- 11 December capture: `packages/fixtures/data/<source>/2026-12-11/components.json`
- Outputs: `packages/validation/results/v1-fixed-run-a`, `v2-run-a`, `v3-run-a`, and `v1-run-2026-12-11`, `v2-run-2026-12-11`, `v3-run-2026-12-11`
- Dashboards, 10 December: `articles/dashboards/v1-dec10-dashboard.html`, `v2-dashboard.html`, `v3-dashboard.html`
- Dashboards, 11 December: `articles/dashboards/v1-dec11-dashboard.html`, `v2-dec11-dashboard.html`, `v3-dec11-dashboard.html`

Commits: `ac8a38f` for the two identical V1 runs, `180eab8` for the 10 December V2 output, `f0fab17` for the 10 December V3 output, `ee289c3` for the three skills in one tree, `aab7390` for the 11 December capture and all three runs.

Repository: [github.com/neerajyv2022/agent-drift](https://github.com/neerajyv2022/agent-drift).

Open Cloudflare's V1 row for the 10th next to the 11th. Then open V3 for both. The first pair moves. The second pair is 479 up, twice. That is the whole observation. A rule written to clear yesterday's degraded children also clears tomorrow's, including a Twilio region that was not degraded when the rule was written. The HashiCorp incident remains only because those services were never in a group. The rule did not spare them. It never saw them.
