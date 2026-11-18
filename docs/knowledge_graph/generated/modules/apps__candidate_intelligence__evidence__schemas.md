---
kind: source-module
source_path: apps/candidate_intelligence/evidence/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: b9c9a7a9457ea0618db7afeba569a21aeb0ed3de869fabd1eb7d06aea99faba1
---

# apps/candidate_intelligence/evidence/schemas.py

> Candidate Intelligence — Evidence Schemas. Atomic, verifiable evidence records that form the foundation of answer generation. Each evidence record represents a single verifiable claim with provenance.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/evidence/schemas.py` (sha256 `b9c9a7a9457ea061…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/evidence/schemas.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12938 bytes |
| Source sha256 | `b9c9a7a9457ea0618db7afeba569a21aeb0ed3de869fabd1eb7d06aea99faba1` |

## Entry points

- `EntityType` (public_class, line 19)
- `EvidenceType` (public_class, line 31)
- `VerificationLevel` (public_class, line 45)
- `ContributionType` (public_class, line 54)
- `EvidenceClaim` (public_class, line 67)
- `EvidenceMetrics` (public_class, line 89)
- `EvidenceRecord` (public_class, line 101)
- `ApprovedAnswerEvidence` (public_class, line 172)
- `EvidenceRepository` (public_class, line 198)
- `RetrievedEvidence` (public_class, line 269)
- `MissingEvidence` (public_class, line 287)
- `EvidencePacket` (public_class, line 298)

## Classes

- `EntityType` (line 19) — inherits str, Enum
- `EvidenceType` (line 31) — inherits str, Enum — Nature of the evidence.
- `VerificationLevel` (line 45) — inherits str, Enum
- `ContributionType` (line 54) — inherits str, Enum
- `EvidenceClaim` (line 67) — inherits BaseModel — Single atomic claim within an evidence record.
- `EvidenceMetrics` (line 89) — inherits BaseModel — Quantified, verifiable metrics.
- `EvidenceRecord` (line 101) — inherits BaseModel — Atomic evidence record — the fundamental unit of candidate intelligence.
  - methods: `get_verified_claims`, `get_technologies`
- `ApprovedAnswerEvidence` (line 172) — inherits BaseModel — Evidence linking an approved answer to its source evidence.
- `EvidenceRepository` (line 198) — inherits BaseModel — Complete evidence repository for a candidate.
  - methods: `add_evidence`, `get_evidence`, `get_by_type`, `get_by_technology`, `get_by_domain`, `get_verified`, `_rebuild_indices`
- `RetrievedEvidence` (line 269) — inherits BaseModel — Evidence retrieved for a specific question.
- `MissingEvidence` (line 287) — inherits BaseModel — Evidence gap identified during retrieval.
- `EvidencePacket` (line 298) — inherits BaseModel — Complete evidence packet for a question.
  - methods: `get_high_relevance`, `get_verified_evidence`, `get_all_supporting_facts`, `get_all_technologies`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__matching__init|apps/application_intelligence/matching/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__evidence_selector|apps/application_intelligence/resume/evidence_selector.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__memory__approved_answers|apps/candidate_intelligence/memory/approved_answers.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__retrieval__retriever|apps/candidate_intelligence/retrieval/retriever.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__validation__validator|apps/candidate_intelligence/validation/validator.py]] — evidence: `static_import`
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

