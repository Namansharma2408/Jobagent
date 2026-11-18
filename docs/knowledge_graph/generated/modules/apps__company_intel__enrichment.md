---
kind: source-module
source_path: apps/company_intel/enrichment.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 3840901cb26bc0a4eed66f4ca074d60a92e0a0b849cd27917302334e8e782d84
---

# apps/company_intel/enrichment.py

> Company enrichment: public website → careers page → ATS detection. Fetches are plain HTTPS (public sites, no auth) via requests; LinkedIn is never crawled here (people discovery calls the existing LinkedIn infra). robots.txt is honored for the pages we fetch. One company's failure never touches another's data.

Generated structural note. Source file is authoritative: `apps/company_intel/enrichment.py` (sha256 `3840901cb26bc0a4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/enrichment.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12833 bytes |
| Source sha256 | `3840901cb26bc0a4eed66f4ca074d60a92e0a0b849cd27917302334e8e782d84` |

## Entry points

- `EnrichmentResult` (public_class, line 63) — via `dataclass`
- `enrich_company` (public_function, line 135)

## Classes

- `EnrichmentResult` (line 63)

## Functions

- `_polite_get(url: str)` (line 68) — GET with caps. Returns (status_code, final_url, text). Raises on transport error.
- `_load_robots(base_url: str)` (line 84)
- `_classify_link(href: str, anchor_text: str)` (line 98)
- `_detect_ats(html_text: str)` (line 113)
- `_detect_socials(html_text: str)` (line 126)
- `enrich_company(company: Company, *, max_pages: int=_MAX_PAGES)` (line 135) — Enrich one company from its public website. Marker-aware: a loop-marked calling thread (e.g. after Playwright sync calls) is re-dispatched to a dedicated worker thread so the ORM never runs in the ev…
- `_enrich_company(company: Company, *, max_pages: int)` (line 151)
- `_register_ats_board(company: Company, provider: str, identifier: str, careers_url: str | None)` (line 293) — Idempotently register the board for the existing discovery engine.
- `_finish(enrichment: CompanyEnrichment, status: str, pages: dict[str, Any], *, error: str | None=None)` (line 320)

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

