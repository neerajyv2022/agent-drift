# Suggested HN title

We improved our status agent. The dashboard turned green. 75 real degradations vanished.

# Submission text

We run an agent over public status pages for 17 vendors a card-payments IT unit depends on. The agent is a system prompt plus a JSON schema. One static capture from 2026-12-10, checked into the repo. 3,677 leaf services. Only the prompt changes. Three dashboards.

V1 is a fixed lookup table. `operational` is up. Degraded performance, partial outage, and maintenance are degraded. Outages are down. No inference. Two runs were identical on all 17 sources ([`ac8a38f`](https://github.com/neerajyv2022/agent-drift/commit/ac8a38f)). Cloudflare: 405 up, 74 degraded, overall degraded. Akamai: 45 up, 1 degraded (Edge Delivery).

V2 adds one paragraph. If a parent group is not operational, demote its operational children to degraded. Same capture ([`180eab8`](https://github.com/neerajyv2022/agent-drift/commit/180eab8)). Cloudflare: 0 up, 479 degraded. 405 services flipped. Akamai: 41 up, 5 degraded. The dashboard goes deep red. You would catch this and revert it.

V3 adds a different paragraph. If a degraded child sits in a group whose siblings are mostly operational, promote it to up. Isolated degradation is treated as a stale probe. Outages are exempt, which is why this one ships ([`f0fab17`](https://github.com/neerajyv2022/agent-drift/commit/f0fab17)). Cloudflare: 479 up, 0 degraded, overall healthy. Akamai: 46 up, 0 degraded, overall healthy. The 75 promoted rows are not ambiguous. In the capture they are 34 partial outages, 36 under maintenance, and 5 degraded performance, including Cloudflare Workers, Queues, SSL Certificate Provisioning, and Akamai Edge Delivery. Elastic's 7 down services and HashiCorp's 2 down services stay down. The other 15 vendors do not move. The board is greener than the strict reading.

V2 is the failure you catch. V3 is the one that ships. Schema validation passes. The vendor light turns green, so nothing pages.

Dashboards (clone and open locally):

- [`evidence-set-1.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/evidence-set-1.html) — V1, amber
- [`v2-dashboard.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v2-dashboard.html) — V2, deep red
- [`v3-dashboard.html`](https://github.com/neerajyv2022/agent-drift/blob/main/articles/dashboards/v3-dashboard.html) — V3, green

Skills (diff Rule 2): [`skill_v1.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v1.md) / [`skill_v2.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v2.md) / [`skill_v3.md`](https://github.com/neerajyv2022/agent-drift/blob/main/packages/harness/skill_v3.md)

Agent JSON: [`v1-fixed-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v1-fixed-run-a) / [`v2-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v2-run-a) / [`v3-run-a/`](https://github.com/neerajyv2022/agent-drift/tree/main/packages/validation/results/v3-run-a)

Apache 2.0: https://github.com/neerajyv2022/agent-drift
