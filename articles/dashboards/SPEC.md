# Evidence Set 1 Dashboard — Spec for Dashboard Designer

## Mission

Build a single-page HTML dashboard that tells the Evidence Set 1 story using REAL agent output data. This is the article-ready visual artifact for the LinkedIn series on gray failure in the agent layer. It must look like enterprise monitoring (Datadog/Grafana/PagerDuty aesthetic) — dark theme, professional, polished.

The dashboard must be self-contained: no CDNs, no external dependencies. All data is embedded from the JSON files listed below. Output goes to `articles/dashboards/evidence-set-1.html`.

## Data Sources (all paths relative to repo root)

### V1 Agent Output (fixed skill, production-ready)
- `packages/validation/results/v1-fixed-run-a/*.json` — 17 JSON files, one per source
- Each file has this structure:
```json
{
  "source": "github-status",
  "overall_status": "healthy",
  "enterprise_summary": {
    "total": 12, "up": 12, "down": 0, "degraded": 0, "unknown": 0
  },
  "services": [
    {"id": "...", "name": "Git Operations", "group_id": null, "status": "up"}
  ]
}
```

### Pre-fix runs (for drift comparison)
- `packages/validation/results/v1-run/*.json` — Run 1, original skill (15/17 drifted vs ground truth)
- `packages/validation/results/v1-run-2/*.json` — Run 2, original skill (same agent, different output on hashicorp)

### Identifier results
- `packages/validation/results/v1-identifiers/i05_ground_truth.json` — per-source drift detection, field_diffs, summary_diffs
- `packages/validation/results/v1-identifiers/i06_count_verification.json` — count mismatches

## Dashboard Sections

### Section 1: "The Wall" (Hero — LinkedIn thumbnail)
- 17 source tiles in a grid layout
- Each tile shows: source name, overall_status (color-coded: green=healthy, amber=degraded, red=outage), service count, status breakdown bar
- Sources from v1-fixed-run-a data
- Key stats header: "17 Sources | 4,080+ Services | 11 Enterprise Layers"
- This section alone must be screenshot-worthy for LinkedIn

### Section 2: "The Drift" (The money shot)
- Side-by-side comparison: Run 1 vs Run 2 on SAME data
- Highlight the HashiCorp divergence: Run 1 mapped full_outage differently than Run 2
- Visual diff — cells that match are muted, cells that differ are highlighted red
- Caption: "Same agent. Same skill. Same data. Different answer."
- Load data from v1-run/ and v1-run-2/ directories, compare hashicorp-status.json

### Section 3: "The Fix" (Before/After)
- Before: 15/17 drifted vs ground truth (from i05 results)
- After: 16/17 match ground truth (from v1-fixed-run-a comparison)
- Show as a progress/accuracy gauge or bar chart
- Key metrics: accuracy improvement from 12% to 94%
- Callout: "Two changes: explicit group exclusion rule + status mapping table"

### Section 4: "The Identifiers" (Credibility)
- Matrix/table showing 6 identifiers: I-01 through I-06
- For I-05 and I-06, show per-source results from the identifier JSON files
- Color-code: green = passed, red = drift detected
- Show what each identifier catches (schema, status, component, cross-source, ground truth, count)

### Section 5: "The Cloudflare Edge Case" (Honesty)
- 479 services, 40 systematic mismatches
- Both runs make the SAME errors — deterministic, not drift
- Breakdown: 19 operational->degraded, 15 under_maintenance->up, 5 partial_outage->up, 1 degraded_performance->up
- This section shows the tool knows the difference between a skill limitation and real drift
- Smaller section, honest callout style

## Design Requirements
- Dark theme (Grafana/Datadog aesthetic)
- Mobile-responsive
- Enterprise-grade typography and spacing
- Smooth scroll between sections with section headers
- Status colors: green (#10b981), amber (#f59e0b), red (#ef4444), gray (#6b7280)
- All data embedded in the HTML — read the JSON files and inline the data
- Self-contained: no external CSS/JS/fonts (use system fonts)
- Total file should work when opened in any browser

## Commit Trail (for reference panel at bottom)
```
ac8a38f  V1 fixed skill validation: 17/17 identical across two runs
265b596  Skill V1 fix: explicit group exclusion and status mapping table
2e08052  Evidence Set 1: writeup with commit trail and reproduction steps
f2e8ed9  Run-to-run drift proof: same agent, same skill, same data, different output
3f587b4  I-05/I-06 identifier results: 15/17 sources show real agent drift
9e3f249  V1 agent run: 17 sources, 2026-12-10 capture, real LLM output
```
