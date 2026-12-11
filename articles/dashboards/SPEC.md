# Enterprise Vendor Status Dashboard — Spec for Dashboard Designer

## Mission

Build a single-page HTML dashboard that IS the enterprise monitoring view. This is what an IT operations team opens every morning to see the real-time state of their 17 third-party service providers. It is NOT a meta-analysis of agent performance — it's the actual operational dashboard the agent produces.

The data comes from real V1 agent output. Later, V2 agent output will use the same schema and render in the same dashboard — the viewer spots the differences themselves. That is the drift story.

Output: `articles/dashboards/evidence-set-1.html`

## Data Source

`packages/validation/results/v1-fixed-run-a/*.json` — 17 JSON files, one per vendor.

Each file structure:
```json
{
  "source": "github-status",
  "overall_status": "healthy|degraded|outage",
  "enterprise_summary": {
    "total": 12, "up": 12, "down": 0, "degraded": 0, "unknown": 0
  },
  "services": [
    {"id": "...", "name": "Git Operations", "group_id": null, "status": "up"},
    {"id": "...", "name": "API Requests", "group_id": "grp1", "status": "up"}
  ]
}
```

Read ALL 17 files. Embed all data inline in the HTML.

## Dashboard Layout

### Top Bar
- Title: "Enterprise Vendor Status" (or similar operational title)
- Timestamp: "2026-12-10 Capture" (the data date)
- Aggregate stats: total vendors, total services, overall health percentage

### Main Grid: Vendor Tiles (all 17)
Each vendor gets a tile showing:
- **Vendor name** (derived from source, e.g. "cloudflare-status" -> "Cloudflare")
- **Overall status indicator** — color-coded dot/badge (green=healthy, amber=degraded, red=outage)
- **Service count** — total number of services
- **Status breakdown** — small horizontal bar or counts showing up/degraded/down split
- **Expandable/drilldown** — clicking a tile shows the full service list for that vendor

The 17 vendors (from the data):
1. Cloudflare (479 services)
2. Snowflake (688 services)
3. Duo (766 services)
4. Elastic (554 services)
5. Zoom (308 services)
6. Twilio (229 services)
7. PingIdentity (166 services)
8. New Relic (106 services)
9. Shippo (67 services)
10. HashiCorp (62 services)
11. Vercel (59 services)
12. Akamai (46 services)
13. OpsGenie (45 services)
14. EasyPost (40 services)
15. CircleCI (40 services)
16. GitHub (12 services)
17. MongoDB (10 services)

### Drilldown View (per vendor)
When a vendor tile is clicked/expanded, show the full services table:
- Service name
- Status (color-coded: green=up, amber=degraded, red=down, gray=unknown)
- Group (if group_id is present, group services visually)

For large vendors (Cloudflare 479, Duo 766, Snowflake 688, Elastic 554), the drilldown should be scrollable with a search/filter.

### Status Summary Bar (bottom or sidebar)
- How many vendors healthy vs degraded vs outage
- Total services across all vendors
- Services up / degraded / down counts

## Design Requirements

- **Dark theme** — Grafana/Datadog/PagerDuty enterprise monitoring aesthetic
- **This IS a real monitoring dashboard**, not a presentation slide
- **Professional typography** — system fonts (no external fonts)
- **Status colors**: green (#10b981) = up/healthy, amber (#f59e0b) = degraded, red (#ef4444) = down/outage, gray (#6b7280) = unknown
- **Mobile-responsive** — tiles reflow on smaller screens
- **Self-contained** — no CDNs, no external CSS/JS/fonts
- **Interactive** — tile click to expand, filter/search within drilldowns
- **Fast** — this embeds 4,000+ services, so render efficiently (virtual scroll or lazy render for large lists)

## What This Is NOT

- NOT a comparison of agent runs
- NOT a meta-analysis of drift detection
- NOT an accuracy report
- It IS what the agent produces as its view of the world — the operational truth according to V1

## Why This Matters

When we build V2 (subtly different skill), it renders in this SAME dashboard. The viewer opens V1 dashboard and V2 dashboard side by side — and notices that some vendors show different statuses, different service counts, different breakdowns. THAT is the drift story, told through the operational view, not through charts about the agent.
