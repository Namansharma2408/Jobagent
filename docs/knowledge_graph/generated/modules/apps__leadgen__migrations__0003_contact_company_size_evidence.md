---
kind: source-module
source_path: apps/leadgen/migrations/0003_contact_company_size_evidence.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: cdcf5051b01181fe99266aa02deb393d6932c8b49e0076c90ecf1a399d178079
---

# apps/leadgen/migrations/0003_contact_company_size_evidence.py

Generated structural note. Source file is authoritative: `apps/leadgen/migrations/0003_contact_company_size_evidence.py` (sha256 `cdcf5051b01181fe…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/migrations/0003_contact_company_size_evidence.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 619 bytes |
| Source sha256 | `cdcf5051b01181fe99266aa02deb393d6932c8b49e0076c90ecf1a399d178079` |

## Entry points

- `Migration` (public_class, line 6)

## Classes

- `Migration` (line 6) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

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

