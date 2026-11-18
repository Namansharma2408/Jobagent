---
kind: source-module
source_path: apps/email_discovery/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 1f3e36104abea4ae7adc5dc80d65f5c110c757fbbe339c3f28eddadd171c1f9a
---

# apps/email_discovery/models.py

> Email Discovery & Enrichment Models. Relational schema for the self-hosted email discovery system. Models: - EmailCandidate: One discovered email for a contact - CompanyEmailPattern: Learned email pattern for a domain - EmailVerificationResult: Verification outcome for a candidate - EmailDiscoveryRun: Batch run tracking - DiscoverySourceEvidence: Provenance for each discovery

Generated structural note. Source file is authoritative: `apps/email_discovery/models.py` (sha256 `1f3e36104abea4ae…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/models.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9735 bytes |
| Source sha256 | `1f3e36104abea4ae7adc5dc80d65f5c110c757fbbe339c3f28eddadd171c1f9a` |

## Entry points

- `EmailCandidate` (public_class, line 72)
- `CompanyEmailPattern` (public_class, line 120)
- `EmailVerificationResult` (public_class, line 154)
- `EmailDiscoveryRun` (public_class, line 194)
- `DiscoverySourceEvidence` (public_class, line 238)

## Classes

- `EmailCandidate` (line 72) — inherits models.Model — A discovered email candidate for a contact.
  - methods: `__str__`
- `CompanyEmailPattern` (line 120) — inherits models.Model — Learned email pattern for a company domain.
  - methods: `__str__`
- `EmailVerificationResult` (line 154) — inherits models.Model — Verification outcome for an email candidate.
  - methods: `__str__`
- `EmailDiscoveryRun` (line 194) — inherits models.Model — Tracking for a batch email discovery run.
  - methods: `__str__`
- `DiscoverySourceEvidence` (line 238) — inherits models.Model — Provenance for each discovery source.
  - methods: `__str__`

## Functions

- `_uuid()` (line 68)

## Data model

- `EmailCandidate` — django model, table `email_discovery_candidates`
- `CompanyEmailPattern` — django model, table `email_discovery_company_patterns`
- `EmailVerificationResult` — django model, table `email_discovery_verification_results`
- `EmailDiscoveryRun` — django model, table `email_discovery_runs`
- `DiscoverySourceEvidence` — django model, table `email_discovery_source_evidence`

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__api__serializers|apps/email_discovery/api/serializers.py]] — evidence: `static_import`
- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`
- [[apps__email_discovery__core__domain_memory|apps/email_discovery/core/domain_memory.py]] — evidence: `static_import`
- [[apps__email_discovery__core__patterns|apps/email_discovery/core/patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__database|apps/email_discovery/discovery/database.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_discover|apps/email_discovery/management/commands/email_discover.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_stats|apps/email_discovery/management/commands/email_stats.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_verify|apps/email_discovery/management/commands/email_verify.py]] — evidence: `static_import`
- [[apps__email_discovery__migrations__0001_initial|apps/email_discovery/migrations/0001_initial.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__checkpoint|apps/email_discovery/processing/checkpoint.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__deduplication|apps/email_discovery/processing/deduplication.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_patterns|apps/email_discovery/tests/test_patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_verification|apps/email_discovery/tests/test_verification.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

