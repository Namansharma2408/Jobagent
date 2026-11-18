---
kind: source-module
source_path: apps/email_discovery/api/serializers.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: cfb741ef1ef18494fff98805215917f9dd70f7b3ec3d2379dc96420a9f494b44
---

# apps/email_discovery/api/serializers.py

> API Serializers for Email Discovery.

Generated structural note. Source file is authoritative: `apps/email_discovery/api/serializers.py` (sha256 `cfb741ef1ef18494…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/api/serializers.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3789 bytes |
| Source sha256 | `cfb741ef1ef18494fff98805215917f9dd70f7b3ec3d2379dc96420a9f494b44` |

## Entry points

- `DiscoverySourceEvidenceSerializer` (public_class, line 15)
- `EmailCandidateSerializer` (public_class, line 21)
- `EmailCandidateCreateSerializer` (public_class, line 53)
- `EmailVerificationResultSerializer` (public_class, line 68)
- `CompanyEmailPatternSerializer` (public_class, line 90)
- `EmailDiscoveryRunSerializer` (public_class, line 105)
- `EmailDiscoveryRunCreateSerializer` (public_class, line 125)
- `BulkDiscoverRequestSerializer` (public_class, line 131)

## Classes

- `DiscoverySourceEvidenceSerializer` (line 15) — inherits serializers.ModelSerializer
- `EmailCandidateSerializer` (line 21) — inherits serializers.ModelSerializer
  - methods: `get_verification_result`
- `EmailCandidateCreateSerializer` (line 53) — inherits serializers.ModelSerializer
- `EmailVerificationResultSerializer` (line 68) — inherits serializers.ModelSerializer
- `CompanyEmailPatternSerializer` (line 90) — inherits serializers.ModelSerializer
- `EmailDiscoveryRunSerializer` (line 105) — inherits serializers.ModelSerializer
- `EmailDiscoveryRunCreateSerializer` (line 125) — inherits serializers.ModelSerializer
- `BulkDiscoverRequestSerializer` (line 131) — inherits serializers.Serializer

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

