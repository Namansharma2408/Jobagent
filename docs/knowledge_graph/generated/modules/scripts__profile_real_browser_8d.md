---
kind: source-module
source_path: scripts/profile_real_browser_8d.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 010747dc05be3e40acdc37a9182ae952db59259d3629c2243ef353d0fb164b38
---

# scripts/profile_real_browser_8d.py

> Phase 8D — real-browser performance profiling (measurement only). Uses the ACTUAL Playwright browser (persistent profile in data/browser_profile), the EXISTING LinkedIn session, and REAL LinkedIn Easy Apply pages. Dry-run safe: fills are performed by the existing DynamicFormRunner (same as production dry-run) but Submit is NEVER clicked. Review/Next may be clicked only with --allow-advance (never…

Generated structural note. Source file is authoritative: `scripts/profile_real_browser_8d.py` (sha256 `010747dc05be3e40…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/profile_real_browser_8d.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 24388 bytes |
| Source sha256 | `010747dc05be3e40acdc37a9182ae952db59259d3629c2243ef353d0fb164b38` |

## Entry points

- `ms` (public_function, line 52)
- `now` (public_function, line 56)
- `stats_list` (public_function, line 60)
- `form_size_bucket` (public_function, line 80)
- `SleepTracker` (public_class, line 92)
- `safe_body_len` (public_function, line 129)
- `detect_security` (public_function, line 136)
- `profile_application` (public_function, line 151)
- `main` (public_function, line 546)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `SleepTracker` (line 92) — Count page.wait_for_timeout time without changing behavior.
  - methods: `__init__`, `install`, `uninstall`

## Functions

- `ms(sec: float)` (line 52)
- `now()` (line 56)
- `stats_list(values: list[float])` (line 60)
- `form_size_bucket(n: int)` (line 80)
- `safe_body_len(page, timeout=3000)` (line 129)
- `detect_security(page)` (line 136)
- `profile_application(page, job, profile, run_id, app_seq, args, sleep: SleepTracker)` (line 151)
- `_snapshot_counters(rec: dict, ctx, sleep: SleepTracker, base_count: int, base_ms: int)` (line 493)
- `_overhead_probe(page)` (line 518) — Run A (no ctx) vs Run B (with ctx) scanner timing on live DOM.
- `main()` (line 546)

## Imports (first-party)

- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `OLLAMA_MODEL`

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`
- `config/search_config.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

