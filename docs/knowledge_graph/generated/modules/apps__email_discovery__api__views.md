---
kind: source-module
source_path: apps/email_discovery/api/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 12c6e569fa2816567b9d10951649c238bc82f8a4effef4a8b39f8917f5ac4cf8
---

# apps/email_discovery/api/views.py

> API Views for Email Discovery.

Generated structural note. Source file is authoritative: `apps/email_discovery/api/views.py` (sha256 `12c6e569fa281656…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/api/views.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9514 bytes |
| Source sha256 | `12c6e569fa2816567b9d10951649c238bc82f8a4effef4a8b39f8917f5ac4cf8` |

## Entry points

- `EmailCandidateViewSet` (public_class, line 30)
- `EmailVerificationResultViewSet` (public_class, line 81)
- `CompanyEmailPatternViewSet` (public_class, line 88)
- `EmailDiscoveryRunViewSet` (public_class, line 107)
- `EmailDiscoveryStatsViewSet` (public_class, line 197)

## Classes

- `EmailCandidateViewSet` (line 30) — inherits viewsets.ReadOnlyModelViewSet — ViewSet for email candidates.
  - methods: `get_queryset`, `verify`
- `EmailVerificationResultViewSet` (line 81) — inherits viewsets.ReadOnlyModelViewSet — ViewSet for verification results.
- `CompanyEmailPatternViewSet` (line 88) — inherits viewsets.ReadOnlyModelViewSet — ViewSet for company email patterns.
  - methods: `get_queryset`
- `EmailDiscoveryRunViewSet` (line 107) — inherits viewsets.ModelViewSet — ViewSet for discovery runs.
  - methods: `get_serializer_class`, `create`, `retry`
- `EmailDiscoveryStatsViewSet` (line 197) — inherits viewsets.ViewSet — ViewSet for discovery statistics.
  - methods: `list`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__api__serializers|apps/email_discovery/api/serializers.py]] — evidence: `static_import`
- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__init|apps/email_discovery/processing/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__init|apps/email_discovery/providers/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__api__urls|apps/email_discovery/api/urls.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

