---
kind: source-module
source_path: apps/application_intelligence/context/evidence.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: a53111b37484458c6873bb3b4d8179614213f2a4cb00d41ac9996252f0ac58c5
---

# apps/application_intelligence/context/evidence.py

> Evidence tracking for job intelligence extraction.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/evidence.py` (sha256 `a53111b37484458c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/evidence.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2756 bytes |
| Source sha256 | `a53111b37484458c6873bb3b4d8179614213f2a4cb00d41ac9996252f0ac58c5` |

## Entry points

- `ExtractionMethod` (public_class, line 10)
- `EvidenceQuality` (public_class, line 16)
- `ExtractedFact` (public_class, line 23) — via `dataclass`
- `EvidenceBundle` (public_class, line 54) — via `dataclass`

## Classes

- `ExtractionMethod` (line 10) — inherits str, Enum
- `EvidenceQuality` (line 16) — inherits str, Enum
- `ExtractedFact` (line 23) — A single extracted fact with full provenance.
  - methods: `to_dict`
- `EvidenceBundle` (line 54) — Collection of evidence for a compound field.
  - methods: `add_fact`, `to_dict`, `get_value`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__job_normalizer|apps/application_intelligence/context/job_normalizer.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__parser|apps/application_intelligence/context/parser.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

