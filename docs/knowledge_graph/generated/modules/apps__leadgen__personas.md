---
kind: source-module
source_path: apps/leadgen/personas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: fd89ccb2fc0031421768a1fb611886549c632bcc608144e7ded2ab848692cc6f
---

# apps/leadgen/personas.py

> Persona classification for hiring decision-makers. The classifier is deterministic (no LLM, no network) and *evidence based*: a persona is only assigned when a title matches an explicit pattern from the persona definition. A title that merely contains the word "manager" is never a persona. Every classification carries: ``persona`` the persona bucket (Tier A / Tier B / Tier C / unclassified); ``se…

Generated structural note. Source file is authoritative: `apps/leadgen/personas.py` (sha256 `fd89ccb2fc003142…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/personas.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18975 bytes |
| Source sha256 | `fd89ccb2fc0031421768a1fb611886549c632bcc608144e7ded2ab848692cc6f` |

## Entry points

- `TitleRule` (public_class, line 122) — via `dataclass(frozen=True)`
- `PersonaClassification` (public_class, line 376) — via `dataclass`
- `normalize_title` (public_function, line 405)
- `normalize_person_name` (public_function, line 414)
- `split_name` (public_function, line 432)
- `classify_title` (public_function, line 494)
- `persona_label` (public_function, line 623)

## Classes

- `TitleRule` (line 122)
- `PersonaClassification` (line 376)
  - methods: `is_persona`

## Functions

- `_rx(pattern: str)` (line 131)
- `normalize_title(title: str | None)` (line 405) — Normalize a job title for comparison (case/punctuation/accents).
- `normalize_person_name(name: str | None)` (line 414) — Normalize a person name for comparison. Accents are folded and punctuation dropped, but the original spelling is never used as the display value.
- `split_name(full_name: str | None)` (line 432) — Split a full name into ``(first, last)`` without inventing parts.
- `_detect_seniority(title: str)` (line 443)
- `_looks_historical(title: str)` (line 450)
- `_has_non_technical_domain(normalized: str)` (line 455) — Whether the title names a non-technical business domain.
- `_references_another_role(normalized: str)` (line 460) — Whether the title names a role the person does not hold. "Chief of Staff to CEO" mentions the CEO but the person is the chief of staff; "Founder Mode" is a phrase, not a role.
- `_looks_like_a_role(title: str)` (line 476) — Whether a title reads like a role at all. "founder's letter" and "our new engineering manager" are phrases that a page happens to print next to a name; they are not a job title and must never produce…
- `classify_title(title: str | None, *, company_industry: str | None=None)` (line 494) — Classify a job title into a persona bucket. ``company_industry`` is only used to document *why* a Tier C classification is conditional; the caller decides whether the company meets the industry and s…
- `persona_label(persona: str)` (line 623)

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__dedup|apps/leadgen/dedup.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

