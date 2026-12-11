# Suggested HN title

Same status-page skill, next day, hid 79 rows including a new Twilio degradation

# Submission text

Three system prompts, two captures of 18 vendor status pages (10 and 11 December 2026, 17 Statuspage v2 scored, GCP captured but unscored), dated JSON in the repo. 3,677 leaves on the 10th.

V1 is a lookup table. Two runs on the 10th match (`ac8a38f`), and they match the dated files 3,677/3,677. The "16 of 17" line in that commit is the comparator reading Cloudflare's undated file from 8 December (403 up, 76 degraded). Cloudflare on the dated 10 December file: 405 up, 74 degraded.

V2 demotes operational children of a non-operational group. 409 rows on the 10th, all up to degraded (`180eab8`). Cloudflare becomes 0/479. Akamai 41/5, including Image Management. Vendor overall status changes on 0 of 17. Degraded is amber in the CSS. The page stays red because 9 services are down in every version.

V3 promotes a degraded-class child to up when most siblings are operational. The V1-to-V3 diff is +16/−9 and also deletes "never infer" and "never default to up" (`ee289c3`). On the 10th it rewrites 75 rows (`f0fab17`): 34 partial-outage PoPs, 36 maintenance PoPs, 5 `degraded_performance`. Workers, Queues, and SSL Certificate Provisioning are in that last bucket, not in the partial outages. Two tiles, Cloudflare and Akamai, go healthy. The page stays an outage.

We did not edit the rule. On the 11th the pages changed and V1 reported the change — 54 rows: Cloudflare +15 degraded and 12 recovered, HashiCorp 24 services (23 regions + `HCP Infragraph Snapshots`) up to degraded, Twilio `Voice, Middle East & Africa` newly degraded. V3 hides 79 (`aab7390`), including that Twilio row. Cloudflare's V3 count is 479 up on both days. The HashiCorp 24 stay visible only because they have no `group_id`. Group status equals the worst child on 345/345 groups. The 10th used Claude Sonnet 4.6; the 11th used Grok workers. Both match the mechanical rule on every row. Dispatch ids: `ctx_edb7e117f7b0`, `ctx_c7ed7fcf6862`, `ctx_4b1e910ecddc`.

https://github.com/neerajyv2022/agent-drift
