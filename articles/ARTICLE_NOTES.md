# Article Notes — Captured from working sessions

These are raw thoughts, framing ideas, and publishing strategy notes captured during development. The Story Writer should use these when drafting article copy.

---

## 2026-12-11 — Evidence Set 1 complete, dashboard in progress

### Framing: V1 fix is not the story

**Neeraj:** The first run of V1 vs the polished version is expected. Our skill was bad. I can publish this against a commit and say "getting close to a prod-ready V1 as we could get without solving the problem." People are using similar agents.

**Key insight:** The V1 fix (group exclusion, status mapping table) is table stakes — it's what any competent team would do after seeing bad output. The interesting part is that people are deploying agents like this WITHOUT the drift detection to even know their skill is bad. The fix proves the tool works. The story is: how do you know you need the fix in the first place?

**Neeraj:** Now the actual work starts.

This means Evidence Set 1 is the warm-up, the credibility foundation. The real article content comes from V2 — injection testing, skill drift, data contract drift. That's where silent failure lives.

### Publishing strategy

**Platforms identified:**
- **LinkedIn** — primary platform, enterprise audience (IT leaders, JPMC peers)
- **Hacker News** (news.ycombinator.com) — engineer audience, viral potential. Title hook: "We proved LLM agents silently produce different answers on identical input"
- **Reddit** — r/MachineLearning, r/programming — technical depth audience
- **dev.to** — developer community
- **lobste.rs** — curated tech community (invite-only)

**LinkedIn scroll-stopper:** A single visual that makes an enterprise leader pause. The dashboard Section 1 ("The Wall" — 17 source tiles) is the thumbnail.

**HN/Reddit hook:** Sections 2 and 4 — the technical proof (run-to-run drift, identifier framework). Engineers want the evidence, not the marketing.

**LinkedIn hook:** Sections 1 and 3 — the scale and the fix. Enterprise leaders want "how big is this" and "what do I do about it."

### Dashboard sections (agreed)

1. **"The Wall" (hero)** — 17 source tiles, color-coded status. "17 Sources | 4,080+ Services | 11 Enterprise Layers." Screenshot-worthy for LinkedIn thumbnail.
2. **"The Drift" (money shot)** — Side-by-side Run 1 vs Run 2, HashiCorp cell highlighted. Caption: "Same agent. Same skill. Same data. Different answer."
3. **"The Fix" (before/after)** — 15/17 drifted -> 0/17 drifted. Accuracy: 12% -> 94%. "Two changes: explicit group exclusion rule + status mapping table."
4. **"The Identifiers" (credibility)** — 6 identifiers as matrix: I-01 through I-06, per-source results.
5. **"The Cloudflare Edge Case" (honesty)** — 40 systematic mismatches on 479 services. Deterministic, not drift. Shows the tool knows the difference.

### Enterprise angle

Neeraj is an IT unit head in the credit cards business at JPMC. The agent monitors 17 third-party service providers across 11 operational layers. This is not a toy demo — it's what enterprise teams actually need.

The pitch: "Every enterprise using agentic workflows to monitor vendors has this problem. They just don't know it yet because they're not comparing outputs."

### V2 — where the real story lives

V2 will use the same output schema as V1 (confirmed), so dashboards show the same structure with different inferences. The comparison becomes: same data, two agent skills, the identifier catches the subtle differences.

This maps to the article series thesis: gray failure in the agent layer. The agent doesn't crash. It doesn't throw an error. It just quietly gets it wrong — and existing observability doesn't catch it.

### Commit trail for attribution

```
ac8a38f  V1 fixed skill validation: 17/17 identical across two runs
265b596  Skill V1 fix: explicit group exclusion and status mapping table
2e08052  Evidence Set 1: writeup with commit trail and reproduction steps
f2e8ed9  Run-to-run drift proof: same agent, same skill, same data, different output
3f587b4  I-05/I-06 identifier results: 15/17 sources show real agent drift
9e3f249  V1 agent run: 17 sources, 2026-12-10 capture, real LLM output
```

### Dashboard correction (Neeraj, 2026-12-11)

**Neeraj:** Why did we not use all 17 sources in the dashboard? The dashboard should not be a meta one on how the agent performs. The dashboard would simply be the state of these 17 services and sub-services.

**Key principle:** The dashboard IS the operational monitoring view. It shows vendor status, services, sub-services — what an IT ops team actually looks at. NOT a comparison of agent runs or drift analysis charts.

The drift story emerges when you open V1 dashboard next to V2 dashboard — same layout, same vendors, different numbers. The viewer notices the differences themselves. That's infinitely more powerful than explaining it with charts-about-charts.

This means: one dashboard template, multiple data sources (V1, V2, etc.). Same schema, different inferences. The dashboard is the product. The drift is what you see when you compare two of them.
