---
kind: source-module
source_path: apps/wellfound_dom/company_linkedin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 302d2c9342f1f9f0d738166aa1d7a525c8a1b8be4881064195de13717f08038e
---

# apps/wellfound_dom/company_linkedin.py

> Persistent LinkedIn company registry for the Wellfound pipeline. Collects the LinkedIn *company page* URL for every company whose Wellfound application form the agent actually fills, so recruiters and employees can be approached afterward. Storage: JSONL at ``data/wellfound_runs/company_linkedin_registry.jsonl`` (appendable, inspectable, one canonical record per company). Safety contract (mirrors…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/company_linkedin.py` (sha256 `302d2c9342f1f9f0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/company_linkedin.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23527 bytes |
| Source sha256 | `302d2c9342f1f9f0d738166aa1d7a525c8a1b8be4881064195de13717f08038e` |

## Entry points

- `normalize_company_name` (public_function, line 62)
- `normalize_linkedin_company_url` (public_function, line 69)
- `classify_company_linkedin_url` (public_function, line 75)
- `verify_company_identity` (public_function, line 110)
- `extract_company_page_urls` (public_function, line 159)
- `blank_record` (public_function, line 172)
- `CompanyLinkedinRegistry` (public_class, line 193)
- `discover_company_linkedin` (public_function, line 471)
- `collect_page_linkedin_signals` (public_function, line 586)

## Classes

- `CompanyLinkedinRegistry` (line 193) — JSONL-backed canonical-per-company LinkedIn registry. Writes are corruption-resistant: new records are appended with flush+fsync; updates rewrite via temp-file + atomic rename. Reruns are idempotent…
  - methods: `__init__`, `_read_all`, `_write_all_atomic`, `_append_one`, `_upsert`, `get`, `record_form_filled`, `record_outcome`, `set_linkedin`, `summary`, `export_csv`

## Functions

- `_utcnow()` (line 58)
- `normalize_company_name(name: str)` (line 62) — Canonical lowercase key: collapsed whitespace, stripped punctuation.
- `normalize_linkedin_company_url(url: str)` (line 69) — Canonical ``https://www.linkedin.com/company/<slug>`` URL, or ``""``.
- `classify_company_linkedin_url(url: str)` (line 75) — Classify a candidate LinkedIn company URL. Returns ``(canonical_url, reason)``. Only ``/company/<slug>`` URLs yield a canonical URL of the form ``https://www.linkedin.com/company/<slug>`` (query, fra…
- `verify_company_identity(company_name: str, linkedin_url: str, *, website: str='', evidence: str='')` (line 110) — Check a discovered URL plausibly belongs to ``company_name``. Returns ``(verified, confidence, notes)`` with confidence in ``{"high", "medium", "low"}``. Evidence used, in order: slug-vs-name token o…
- `extract_company_page_urls(html: str)` (line 159) — Return canonical LinkedIn *company* URLs found in ``html`` (deduped). Personal profiles and other LinkedIn paths are ignored.
- `blank_record(company_name: str)` (line 172)
- `discover_company_linkedin(company_name: str, *, website: str='', wellfound_company_url: str='', wellfound_html: str='', website_html: str='', known_url: str='', search_fn=None)` (line 471) — Ordered, safe LinkedIn company-URL discovery. Never raises. Order: (1) Wellfound company-profile outbound links, (2) company website social links, (3) existing verified registry/DB URL, (4) optional…
- `collect_page_linkedin_signals(page)` (line 586) — Best-effort snapshot of LinkedIn/company signals from a live page. Returns ``(html, company_href)``; never raises, never navigates. The HTML feeds step-1 discovery; ``company_href`` is the first ``/c…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`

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
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

