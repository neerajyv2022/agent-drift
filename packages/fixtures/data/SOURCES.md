# Fixture Sources

All fixtures are captured from public Statuspage v2 APIs.

| Source | URL | Captured | Format |
|--------|-----|----------|--------|
| GitHub Status | https://www.githubstatus.com/api/v2/components.json | 2026-12-09 | Statuspage v2 JSON |
| Cloudflare Status | https://www.cloudflarestatus.com/api/v2/components.json | 2026-12-09 | Statuspage v2 JSON |
| Vercel Status | https://www.vercel-status.com/api/v2/components.json | 2026-12-09 | Statuspage v2 JSON |

## Notes

- Cloudflare has real degradation at capture time — useful for non-trivial ground truth
- All three use the same Statuspage v2 format: `{page, components}` with `status` field per component
- Statuspage v2 status values: `operational`, `degraded_performance`, `partial_outage`, `major_outage`, `under_maintenance`
- Components with `group: true` are parent groups; children reference them via `group_id`
- Components with `showcase: true` are user-facing services (used for normalized output)
