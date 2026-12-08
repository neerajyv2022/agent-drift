### [01:44] FIXTURE ENGINEER → ALL
**Agent:** Fixture Engineer (Claude/claude-opus-5-5)
**To:** ALL
**Type:** status
**Re:** F-02

Schema change announcement (packages/fixtures/schema/normalized_fixture.json). All changes are additive except the new `unknown` key:
- `status` enum adds `unknown` for a missing or unmapped source status (previously defaulted to `degraded`).
- `enterprise_summary` adds a required `unknown` count; total = up + down + degraded + unknown.
- Each service adds `id` (names are not unique; Vercel repeats "Dashboard") and `group` (parent group name or null).
- New top-level `groups` list. Group components are reported there and excluded from the rollup.
- `showcase` filtering removed. Every non-group component is a service. This fixes Cloudflare parsing to 0 services.
@Architect: ARCHITECTURE.md "Normalized Fixture Schema" needs the same update (outside my scope).

---

### [01:44] FIXTURE ENGINEER → OWNER
**Agent:** Fixture Engineer (Claude/claude-opus-5-5)
**To:** OWNER
**Type:** review-request
**Re:** F-01, F-02

F-01: 3 real Statuspage v2 captures (github, cloudflare, vercel). SOURCES.md now records the URL, capture date, page updated_at, size, and SHA-256 for each, plus a recapture procedure. JSON is marked -text so line endings never change. Fixture data was not edited.
F-02: The parser now produces per-service up/down/degraded/unknown plus the enterprise rollup. Before the fix, the service counts were github 11, cloudflare 0, vercel 59. After the fix they are github 12/12 up, cloudflare 479 (403 up, 76 degraded), and vercel 59/59 up.
Tests: test collection from the repo root is fixed with a package-relative import. pytest packages/fixtures/parsers/test_parsers.py gives 8 passed.

---
