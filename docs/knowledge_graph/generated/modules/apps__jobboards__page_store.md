---
kind: source-module
source_path: apps/jobboards/page_store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 28e465476c9c3c4a2a948e3c6503ac6ea48945baaaa0bf3fe514106d4134d70c
---

# apps/jobboards/page_store.py

> SQLite-backed store for career page monitoring. Two concerns live here: 1. The page registry: every career page URL with its company label, detected platform, health status and last-scan bookkeeping. It is synced from config/career_pages.txt on every run, so the txt file stays the human-editable source of truth while SQLite adds history. 2. The seen-jobs snapshot: a fingerprint of every job ever…

Generated structural note. Source file is authoritative: `apps/jobboards/page_store.py` (sha256 `28e465476c9c3c4a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/page_store.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13087 bytes |
| Source sha256 | `28e465476c9c3c4a2a948e3c6503ac6ea48945baaaa0bf3fe514106d4134d70c` |

## Entry points

- `utc_now` (public_function, line 82)
- `normalize_title` (public_function, line 86)
- `company_from_url` (public_function, line 90)
- `job_fingerprint` (public_function, line 127)
- `PageEntry` (public_class, line 155) — via `dataclass`
- `SeenJob` (public_class, line 162) — via `dataclass`
- `PagesStore` (public_class, line 173)

## Classes

- `PageEntry` (line 155)
- `SeenJob` (line 162)
- `PagesStore` (line 173)
  - methods: `__init__`, `close`, `sync_registry`, `enabled_pages`, `all_pages`, `record_health`, `set_platform`, `health_summary`, `register_seen`, `known_job_keys`, `mark_applied`, `new_jobs_since`, `recent_jobs`, `_row_to_seen`, `get_meta`, `set_meta`

## Functions

- `utc_now()` (line 82)
- `normalize_title(title: str)` (line 86)
- `company_from_url(url: str)` (line 90) — Best-effort company slug from a career page URL. Prefers the first meaningful path segment (boards.greenhouse.io/acme -> acme), falls back to the tenant subdomain (acme.wd1.myworkdayjobs.com -> acme).
- `job_fingerprint(platform: str, company: str, raw_id: str, title: str, href_or_url: str)` (line 127) — Stable identity for a posting across scans. ATS postings have stable hrefs (/jobs/<id>), so raw id + href path carries the identity; the normalized title keeps generic sites (where hrefs churn) detec…

## Data model

- SQL table `meta` created or referenced here.
- SQL table `pages` created or referenced here.
- SQL table `seen_jobs` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__api|apps/jobboards/api.py]] — evidence: `static_import`
- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__jobboards__page_monitor|apps/jobboards/page_monitor.py]] — evidence: `static_import`
- [[scripts__health_check_career_pages|scripts/health_check_career_pages.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/pages.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

