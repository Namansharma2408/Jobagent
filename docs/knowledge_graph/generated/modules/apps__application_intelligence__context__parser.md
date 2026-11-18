---
kind: source-module
source_path: apps/application_intelligence/context/parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: fa167cc21ae365471569bdbeddb6e7e1cffbd3c17ae95289921ed99e32f6b626
---

# apps/application_intelligence/context/parser.py

> Deterministic extractors for Job Description parsing. Regex-based, zero-LLM utilities that extract structured facts from raw JD text. Each extractor returns (value, evidence_span, confidence) tuples for provenance tracking.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/parser.py` (sha256 `fa167cc21ae36547…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/parser.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 34631 bytes |
| Source sha256 | `fa167cc21ae365471569bdbeddb6e7e1cffbd3c17ae95289921ed99e32f6b626` |

## Entry points

- `ExtractionMethod` (public_class, line 15)
- `EvidenceQuality` (public_class, line 21)
- `ExtractedFact` (public_class, line 28) — via `dataclass`
- `extract_salary` (public_function, line 224)
- `extract_experience_years` (public_function, line 264)
- `extract_work_mode` (public_function, line 342)
- `extract_employment_type` (public_function, line 368)
- `extract_sponsorship` (public_function, line 392)
- `extract_work_authorization` (public_function, line 416)
- `extract_location` (public_function, line 440)
- `extract_seniority` (public_function, line 491)
- `extract_job_family` (public_function, line 542)
- `extract_skills` (public_function, line 594)
- `extract_education` (public_function, line 642)
- `extract_section_text` (public_function, line 684)
- `split_into_sections` (public_function, line 713)
- `extract_all_deterministic` (public_function, line 747)
- `merge_facts_into_bundles` (public_function, line 791)

## Classes

- `ExtractionMethod` (line 15) — inherits str, Enum
- `EvidenceQuality` (line 21) — inherits str, Enum
- `ExtractedFact` (line 28) — A single extracted fact with provenance.

## Functions

- `extract_salary(text: str)` (line 224) — Extract salary/compensation information from text.
- `extract_experience_years(text: str)` (line 264) — Extract years of experience requirements.
- `extract_work_mode(text: str)` (line 342) — Extract work mode (remote/hybrid/onsite).
- `extract_employment_type(text: str)` (line 368) — Extract employment type.
- `extract_sponsorship(text: str)` (line 392) — Extract visa sponsorship status.
- `extract_work_authorization(text: str)` (line 416) — Extract work authorization requirements.
- `extract_location(text: str)` (line 440) — Extract job location information.
- `extract_seniority(text: str)` (line 491) — Extract seniority level from job title and description.
- `extract_job_family(text: str)` (line 542) — Extract job family/technical specialization.
- `extract_skills(text: str)` (line 594) — Extract technical skills mentioned in the JD.
- `extract_education(text: str)` (line 642) — Extract education requirements.
- `extract_section_text(text: str, heading_patterns: list[str])` (line 684) — Extract text following a section heading.
- `split_into_sections(text: str)` (line 713) — Split JD text into semantic sections based on headings.
- `extract_all_deterministic(text: str, source_url: str='')` (line 747) — Run all deterministic extractors on the text and return organized facts.
- `merge_facts_into_bundles(facts_by_category: dict[str, list[ExtractedFact]])` (line 791) — Convert extracted facts into structured bundles for schema population.

## Imports (first-party)

- [[apps__application_intelligence__context__evidence|apps/application_intelligence/context/evidence.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__context__init|apps/application_intelligence/context/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

