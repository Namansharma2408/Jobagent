---
kind: source-module
source_path: apps/email_discovery/discovery/company_resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 99bd85fa4d69a5c2264ac773917b9497bff4181f3b33f8d749227517cc6db535
---

# apps/email_discovery/discovery/company_resolver.py

> Company Resolver Provider — resolves company name to domain.

Generated structural note. Source file is authoritative: `apps/email_discovery/discovery/company_resolver.py` (sha256 `99bd85fa4d69a5c2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/discovery/company_resolver.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5700 bytes |
| Source sha256 | `99bd85fa4d69a5c2264ac773917b9497bff4181f3b33f8d749227517cc6db535` |

## Entry points

- `CompanyResolverProvider` (public_class, line 18)

## Classes

- `CompanyResolverProvider` (line 18) — inherits EmailDiscoveryProvider — Resolve company name to email domain using public sources.
  - methods: `__init__`, `discover`, `_resolve_domain`, `_is_proper_company_name`, `_resolve_via_wikipedia`, `_make_absolute`, `health_check`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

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

