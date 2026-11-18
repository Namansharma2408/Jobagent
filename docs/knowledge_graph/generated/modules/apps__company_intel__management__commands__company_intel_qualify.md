---
kind: source-module
source_path: apps/company_intel/management/commands/company_intel_qualify.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: b76b7ba40bc247e1179b7d0bd930e2e2b9ef51d2ae188ad5583ec4730b3b83a0
---

# apps/company_intel/management/commands/company_intel_qualify.py

> Score and qualify discovered companies. Examples: python manage.py company_intel_qualify --all python manage.py company_intel_qualify --company finku

Generated structural note. Source file is authoritative: `apps/company_intel/management/commands/company_intel_qualify.py` (sha256 `b76b7ba40bc247e1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/management/commands/company_intel_qualify.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1760 bytes |
| Source sha256 | `b76b7ba40bc247e1179b7d0bd930e2e2b9ef51d2ae188ad5583ec4730b3b83a0` |

## Entry points

- `Command` (public_class, line 19)
- `company_intel_qualify` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 19) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

