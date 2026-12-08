# Fixture Sources

All fixtures are real, unedited captures of public Statuspage v2 APIs (no synthetic data).
They are frozen: tests never fetch live pages.

| Fixture | Source URL | Captured | Page `updated_at` (UTC) | Bytes | SHA-256 |
|---------|------------|----------|-------------------------|-------|---------|
| `github-status/components.json` | https://www.githubstatus.com/api/v2/components.json | 2026-12-09 (IST) | 2026-12-08T19:47:24.683Z | 4197 | `6ee6215aac0b861dc8bee760bb4f3111dc6d53fc6fddccf14e6365123576b120` |
| `cloudflare-status/components.json` | https://www.cloudflarestatus.com/api/v2/components.json | 2026-12-09 (IST) | 2026-12-08T19:49:11.097Z | 177940 | `bd5c3cc6dd65eeed64feaf16ab7ff5597c6265f126fa1385e642320a6e1a009f` |
| `vercel-status/components.json` | https://www.vercel-status.com/api/v2/components.json | 2026-12-09 (IST) | 2026-12-08T17:39:12.103Z | 21674 | `0183865fe47ee0375d0e2d1080a6fae34560093b1d4e338d4769e91b2f048796` |

The captures were committed at 2026-12-09 01:23 IST (2026-12-08T19:53Z), so each was taken
after its page's `updated_at` and before that commit. The parser reports `captured_at` from
the page's `updated_at`, which keeps parsed output deterministic.

## State Each Fixture Represents

Counts are from `parsers/statuspage_v2.py` (every non-group component is a service; groups listed separately).

| Fixture | Services | up | degraded | down | unknown | Groups | Notes |
|---------|----------|----|----------|------|---------|--------|-------|
| GitHub | 12 | 12 | 0 | 0 | 0 | 0 | All operational. One component is a pointer, "Visit www.githubstatus.com for more information", and is counted as a service like the rest. |
| Cloudflare | 479 | 403 | 76 | 0 | 0 | 8 (all degraded) | Real degradation at capture time: 39 `under_maintenance`, 34 `partial_outage`, 3 `degraded_performance`. Mostly per-datacenter components grouped by region. Cloudflare never sets `showcase`. |
| Vercel | 59 | 59 | 0 | 0 | 0 | 8 (all up) | All operational. Some leaf names repeat group names (two "Dashboard" leaves plus a "Dashboard" group, and an "Observability" leaf plus group), so identify components by `id`, not `name`. |

## Reproducing / Recapturing

Verify the frozen bytes:

```powershell
Get-FileHash packages/fixtures/data/*/components.json -Algorithm SHA256
```

```sh
sha256sum packages/fixtures/data/*/components.json
```

`packages/fixtures/data/.gitattributes` marks `*.json -text` so checkouts never rewrite line endings.

To take a new capture, save the raw response unmodified into a new dated fixture directory. Do not overwrite these files:

```sh
curl -sS https://www.githubstatus.com/api/v2/components.json -o components.json
```

Then record the URL, capture time, `updated_at`, size, and hash in this file.

## Format Notes

- All three use the Statuspage v2 format, `{page, components}`, with a `status` field on each component.
- Status values map as follows: `operational` → up; `degraded_performance`, `partial_outage`, `under_maintenance` → degraded; `major_outage` → down. A missing or unrecognized status → unknown.
- Components with `group: true` are parent groups; children reference them through `group_id`.
- `showcase` is not used for filtering. Cloudflare sets it to false on every component, so filtering on it would drop every Cloudflare service.
