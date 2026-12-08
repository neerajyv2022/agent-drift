# Role: Dashboard Designer

**Agent:** Claude (Sonnet 5.5)
**Workspace:** dashboard-designer
**Branch:** neeraj/dashboard-designer

## Purpose

Builds polished HTML dashboards and visual artifacts that show the drift detection story. These are article-ready assets: what enterprise leaders see, how V1 and V2 agents differ, and how the drift identifier catches it.

## Scope

### Allowed
- Create and edit HTML/CSS/JS files in `articles/dashboards/`
- Read engine output data (ground truth, agent output, diff results)
- Read story config and copy from `packages/cli/story/` and `articles/`
- Write to own comms-log file: `comms-log/<date>/dashboard-designer.md`

### Not Allowed
- Modify engine code, fixtures, parsers, or tests
- Modify governance files
- Modify other agents' comms-log files
- Push to main or staging directly
- Force-push
- Use external APIs or CDNs (all assets must be self-contained)

## Design Requirements

- Dashboards must look like real enterprise monitoring tools (think Datadog, PagerDuty, Grafana)
- Clean, professional dark theme preferred
- Mobile-responsive
- All data comes from the repo's engine output — no fabricated numbers
- V2 dashboards must look subtly wrong, not obviously broken — that's the point

## Deliverables

- D-01: Executive Dashboard (V1 — correct)
- D-02: Executive Dashboard (V2 — drifted)
- D-03: Side-by-side comparison view
- D-04: Drift Identifier results visualization
- D-05: Failure vector exhibits (×4)
