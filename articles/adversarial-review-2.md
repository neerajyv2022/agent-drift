# Adversarial review, round 2

Reviewed `articles/three-acts-article.md` and `articles/three-acts-hn-post.md` at `9e31c23` in the sprint2 checkout, against the skill files, both dated captures, the six result directories, and the seven dashboard HTML files.

I reapplied the three rules to every non-group component on both days and diffed that against the result JSON. V1, V2, and V3 each match the rule on every row: 0 id mismatches, 0 status mismatches. The round 1 count fixes that I rechecked are in the files. The rewrite then added new false sentences, mostly in the lede and in the gloss around a number that is itself right.

## What lands

The spine of the piece matches the JSON.

V1 on the dated 10 December files is 17/17 sources and 3,677/3,677 rows. Run A and run B are identical on id, name, group, and status. The undated Cloudflare file is `updated_at` `2026-12-08T19:49:11.097Z`. It differs from the dated 10 December file on 42 leaf statuses, and 40 of those change the mapped up, degraded, or down value. The undated file is 403 up and 76 degraded. The dated file is 405 up and 74 degraded. `packages/cli/engine/ground_truth.py` lines 167–171 still prefer `<source>/components.json` over the dated directory, which is the 16/17 note in `ac8a38f`. The other undated files (GitHub, New Relic, Snowflake, Twilio, Vercel) match their 10 December leaves, so Cloudflare is the only source that bug moves.

The per-vendor 10 December V1 counts match: Cloudflare 405/74/479 degraded, Akamai 45 up and Edge Delivery degraded, Twilio 227 up and 2 degraded, Elastic 547 up and 7 down, HashiCorp 60 up and 2 down, Duo 766, Snowflake 688, GitHub 12. The 9 down rows are Elastic's 7 `major_outage` components in AWS Bahrain and HashiCorp's `HCP Waypoint` and `HCP Terraform`, both `full_outage` with no `group_id`.

V2 on the 10th demotes 409 rows, all up to degraded: Cloudflare 405, Akamai the four named rows `Cloudlets`, `Global Traffic Management`, `Image Management`, `NetStorage`. No vendor `overall_status` changes. On the 11th the same rule demotes 407: Cloudflare 402, the same four Akamai rows, and `SMS, Middle East & Africa`. Again no vendor light changes. Zero of those flips become down.

V3 promotes 75 on the 10th and 79 on the 11th, all degraded to up. The raw split is right. On the 10th: 34 `partial_outage`, 36 `under_maintenance`, 5 `degraded_performance`. The five are `Workers`, `Queues`, `SSL Certificate Provisioning`, `Beirut, Lebanon - (BEY)`, and Akamai `Edge Delivery`. On the 11th the 77 Cloudflare promotions are 36 `partial_outage`, 39 `under_maintenance`, and `Workers` plus `Queues`. SSL has recovered to `operational`. Seventy-one of 75, and 75 of the 77 Cloudflare rows, are city points of presence. Cloudflare's V3 file is 479 up and 0 degraded on both days. Akamai's V3 file is 46 up on both days. Twilio on the 11th goes from 228 up and 1 degraded to 229 up and 0 degraded.

The day-over-day V1 diff is 54 mapped rows and nothing else: Cloudflare 27 (15 up to degraded, 12 degraded to up), HashiCorp 24, Twilio 3. Leaf ids are unchanged across the two days, 3,677 both times. `Voice, Middle East & Africa` goes from `operational` to `degraded_performance` and has parent `CARRIER NETWORK Middle East & Africa`. `PHONE NUMBERS` and `MARKETING CAMPAIGNS US` go the other way and have no `group_id`, which is why V3 leaves them degraded on the 10th and promotes Voice on the 11th. Singapore, Hong Kong, and Jakarta go up to degraded. Baghdad and Auckland go degraded to up. SSL recovers. The four named HashiCorp regions do move, and all 24 changed HashiCorp rows have a null `group_id`. Elastic's 7 stay `major_outage` on both days, in one group, with six `major_outage` siblings each. A majority test with the outage exemption removed still leaves them down. The exemption saves 0 rows on either day.

Group status equals the worst child on 345/345 groups on the 10th, and again on the 11th, when worst means `partial_outage` outranks `under_maintenance`. Every group has at least one child. Every group's raw status string appears on some child. Mapped group status matches the worst mapped child with 0 mismatches. The "more than half" clause retains 0 grouped degraded-class rows on either day. Every degraded child that had a group was promoted.

The V1-to-V3 diff stat is +16/−9. The CSS amber is `#f59e0b`. All seven dashboards embed the result JSON exactly, and each one has 9 down services, so the estate logic paints the page red on V1, V2, and V3 for both days. Degraded vendor tiles stay amber. V3 on the 10th moves Cloudflare and Akamai to healthy and leaves Twilio degraded. The page does not go green. Dispatch ids in the `aab7390` message match the article. `f0fab17` has no dispatch id. The skills are unchanged from `ee289c3` through the 11 December runs.

## What doesn't land

**The lede has the wrong weekdays.** `articles/three-acts-article.md` line 9 says the Cloudflare tile is healthy on Tuesday and healthy on Wednesday. 10 December 2026 is a Thursday. 11 December 2026 is a Friday.

**"Twenty-four HashiCorp regions" is one product short of true.** Line 7, and the HN post line 15 ("HashiCorp 24 regions"). The 24 `operational` to `degraded_performance` rows are 23 cloud regions plus `HCP Infragraph Snapshots` (`id` `01KWD43BF4B0539JPV0N1FV2DZ`). Line 90's "24 services" is the right noun. The lede and the HN post are not.

**The capture is 18 sources. The article says 17.** Line 29, and HN line 5. Both manifests record `"source_count": 18`. The `aab7390` message, which the article tells the reader to open, starts with "Captured 18 sources". The 18th is `gcp-status`, format `gcp-custom`, a catalog of 241 products and 0 incidents, skipped by the harness. The scored Statuspage set is 17 and the 3,677 is right. The word "capture" is wrong, and it contradicts the commit the piece cites.

**V2 is described as the edit the piece just refused to let V3 be.** Line 48: "V2 adds a paragraph to Rule 2." The diff from `skill_v1.md` to `skill_v2.md` is +15/−9. The nine deleted lines are the title, the Rule 2 heading, and the same safety block V3 deletes: "This table is exhaustive.", "Do not interpret status strings by their English meaning.", the dictionary-lookup sentence, "Never infer a status.", the null sentence, the missing-field sentence, and "Never default to up." Round 1 got that correction for V3 only. V2 still reads as a pure addition.

**"The diff removes three sentences" undercounts the V3 diff.** Line 60. +16/−9 is right. Nine lines come out. Two are the title and the Rule 2 heading. The other seven lines are seven sentences, at `skill_v1.md` lines 64–70. The article names three. The four it skips are the operational definition of "exhaustive": do not read the English, do a dictionary lookup, and the two sentences that say null and missing are `unknown`.

**"The group agrees with the child" is stronger than the files.** Line 121. Worst-child equality on 345/345 does land, under the order above. Agreement with the child V3 rewrites does not. On the 10th, 37 of the 75 promoted rows have a parent status different from their own raw status. On the 11th, 36 of 79. The usual pair is a child in `under_maintenance` inside a regional group whose status is `partial_outage` (Auckland and Baghdad on the 10th are in that set). The group's status equals its worst child, and that string is already on a leaf. It does not equal each promoted child. The skill's rationale, `skill_v3.md` lines 68–71, talks about siblings being operational. It does not say the group status contradicts the child. The article added that verb.

**The 54 misses one raw change the article's own distinction cares about.** Line 86. Fifty-four is the mapped V1 diff, and that arithmetic is right (15+12+24+3). Raw `status` also changes on `Baoji, China - (XIY)`, from `under_maintenance` to `partial_outage`. Both map to degraded, so V1 does not move the row. The section that exists to keep those raw values apart then publishes a capture diff that collapses them.

**Component names the piece treats as exact are not the `name` strings.** Line 74 says "Cloudflare Workers", "Cloudflare Queues", and "Cloudflare SSL Certificate Provisioning". The fields are `Workers`, `Queues`, and `SSL Certificate Provisioning`. Sister rows `Workers AI`, `Workers KV`, `Workers Builds`, `SSL for SaaS Provisioning`, and `Keyless SSL` stay `operational`. A search for "Cloudflare Workers" hits nothing. Twilio in the prose is "Phone Numbers" and "Marketing Campaigns US"; the fields are `PHONE NUMBERS` and `MARKETING CAMPAIGNS US`. The regional rows use `&`, not "and": `Voice, Middle East & Africa`, `SMS, Middle East & Africa`. Image Management was fixed. These were not.

**The HN post reattaches the 10 December totals to 8 December.** `articles/three-acts-hn-post.md` line 9: the undated file is from 8 December, then "Cloudflare that day: 405 up, 74 degraded." That day, in that sentence, is 8 December. The undated file is 403 up and 76 degraded. The 405/74 figure is the dated 10 December file, which the article states correctly and the post does not. The same post says "V1 moves 54 rows." The pages moved. V1 reported them. The article's line 86 has this right.

## What a skeptic asks

The commit messages you cite still say the thing the article now withdraws. `3ed145e`, `ee289c3`, and `f0fab17` say the dashboard goes green. `f0fab17` also says the V2 Cloudflare tile is deep red. The stylesheet is amber `#f59e0b` for degraded, and the page chrome is red because 9 services are down. A reader who opens the commits before the CSS will think the article and the repo disagree. Name `3ed145e`. It is the direction commit, parent `180eab8`, and it records 75 / 74 / 1 before `f0fab17` exists. Its message also claims a green dashboard that commit does not contain.

Which `AWS-us-east-1` moved? HashiCorp has two components with that name, and the same pattern on 21 other region names. On the 11th, `01K7FBWXHZPQE0GVFVZG6V01DA` (position 10) is `operational` and `01K7FBWXHZYZW1KMCD0N182PZ9` (position 35) is `degraded_performance`. No description distinguishes them. `Azure-Canada East` and `HCP Infragraph Snapshots` are the degraded rows without an operational twin. Anyone grepping the name the article prints will find a row that stayed up.

The two days were not the same model. `ac8a38f` says Claude Sonnet 4.6. `aab7390` says Grok workers. The skills did not change. The models did. Both outputs still match the mechanical rule on every row, so the swap did not move a count. The piece should say that, or a careful reader will treat it as the hole.

`packages/fixtures/sources.json` has 12 `enterprise_layer` values. Vercel is "Customer Platform". The skill table has 11 layers and puts Vercel under Developer Platform. Line 29's list of 11 follows the skill blurb.

The result directories' `_spec.md` files are copies of the skill text. The dispatch ids live in the `aab7390` message, as the article says. They are not in the result folder a reader opens first.

The snapshots are `2026-12-10T15:41:15Z` and `2026-12-11T19:49:43Z`. The section title calls that overnight. It is about 28 hours.

## Missing controls

The article already owns the ones that matter most: the rule was fit on the 10 December labels, there was no blinded rewrite, and there is one V3 output for the 10th. V2 and both 11 December skills are also single runs. V1 is the only skill with two identical runs, and only on the 10th.

The majority brake never faces a grouped degraded child it should keep. On both days every degraded-class child that has a group sits in a majority-operational sibling set, so all of them are promoted. The safety rail is untested as a rail. The null-group clause is what actually retains rows: the two Twilio components on the 10th, and the 24 HashiCorp rows on the 11th.

V2's parenthetical list of non-operational group statuses is "degraded, in partial outage, or in maintenance." It does not name `major_outage` or `full_outage`. No operational child of an outage-status group exists on either day, so the broad reading ("not operational") and the narrow reading produce the same 409 and the same 407. This data cannot tell you which one the agent followed. Elastic's up rows are not children of the Bahrain group.

There is no third day, no feed whose groups are wrong, and no case where `major_outage` has mostly operational siblings. GCP is captured and unscored. HashiCorp's payload is `statuspage-v2-partial`: 62 components, no `page` object, duplicate names, zero groups. That is what the API returned (`response_keys` is `["components"]`). It is a thin stand-in for a grouped status page, and it is the example the ending depends on.

## The counterargument

The rule does what it says, and on this file the condition is common. A city in maintenance inside a region that already has partial outages is a bad page for a card-network NOC. Workers, Queues, and a Twilio voice region are not the same object as a PoP, but they are a handful of rows next to hundreds of cities, and the estate stays an outage because Bahrain and the two HCP products are down in every version. Sibling consensus is a noise filter with an explicit threshold, an outage exemption, and a null-group exemption. The 11 December run is the filter behaving stably on data it was not refit to: more hidden rows, same mechanism, HashiCorp still visible because those rows have no parent. The fix for a production agent is not to pretend the override is forbidden by Rule 5. Rule 5 forbids correcting a status on a hunch. Rule 2 orders a mechanical override. Ship the override with the raw status beside it, log every promotion, and page on product rows (`Workers`, `Queues`, `SSL Certificate Provisioning`, `Voice, Middle East & Africa`) even when the tile is healthy. The healthy Cloudflare tile on Friday is the argument for that log. It is not an argument that the filter is random.

## Verdict

I would not publish this draft, and I would not post the HN text. I would publish the article after a short correction pass. The experiment holds. I checked the round 1 numbers again and they are in the files: the raw-status split, Image Management, 17/17 against the dated files, +16/−9, the red page, 407 rather than 409, the Twilio group ids, and an exemption that saves nobody. The two-day result is real. V3 hides 79 rows it was not refit on, including a Twilio voice region that was `operational` when the rule was written, and Cloudflare's V3 tile is 479 up on both days while the capture moves.

What I would change before anyone outside this repo sees it:

1. Thursday and Friday in the lede. Name `HCP Infragraph Snapshots` inside the 24. Say 18 feeds captured, 17 scored, GCP unscored.
2. Give V2 the same diff treatment as V3: +15/−9, and the seven deleted sentences, not three.
3. Replace "the group agrees with the child" with "the group equals its worst child, and 37 of the 75 promoted rows on the 10th do not share that raw status." Mention Baoji.
4. Use the `name` strings. Point the HN sentence at the dated 10 December file. Say the pages changed and V1 reported the change.
5. Name `3ed145e`, say the cited commit messages still call the page green, and say the 11 December runs were Grok after a Claude Sonnet V1 pair. Link `v1-dec11-dashboard.html`, `v2-dec11-dashboard.html`, and `v3-dec11-dashboard.html`. They match the JSON, and the path list at line 139 still says the 10 December boards only.

The round 1 fixes did not introduce a wrong count in the tables. They left V2 under-described, and the new day added a lede that a reader can falsify with a calendar and one component name.
