---
kind: source-module
source_path: scripts/wellfound_dom_run.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 08f9e654e9d362d613b843c91a9c12c82f7bc4e66593068927a0f8c3502d126d
---

# scripts/wellfound_dom_run.py

> Standalone Wellfound DOM bulk runner (same flags as ``main.py``). Examples:: python scripts/wellfound_dom_run.py --listings wellfound-page.html --detail wellfound-job-page.html --mode dry_run --limit 20 python scripts/wellfound_dom_run.py --listings wellfound-page.html --mode review --allow-partial --batch-size 5 Safe defaults: ``dry_run`` mode and submission disabled. ``submit`` mode requires ``…

Generated structural note. Source file is authoritative: `scripts/wellfound_dom_run.py` (sha256 `08f9e654e9d362d6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/wellfound_dom_run.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 5457 bytes |
| Source sha256 | `08f9e654e9d362d613b843c91a9c12c82f7bc4e66593068927a0f8c3502d126d` |

## Entry points

- `parse_args` (public_function, line 40)
- `main` (public_function, line 68)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `parse_args()` (line 40)
- `main()` (line 68)

## Imports (first-party)

- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

