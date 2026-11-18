---
kind: source-module
source_path: apps/email_discovery/discovery/public_web.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 8ab6c6dec80aa0b951a246174488edb14d066a43014cbebf58ed234e23bca441
---

# apps/email_discovery/discovery/public_web.py

> Public Website Email Extraction Provider — extracts emails from company websites.

Generated structural note. Source file is authoritative: `apps/email_discovery/discovery/public_web.py` (sha256 `8ab6c6dec80aa0b9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/discovery/public_web.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11943 bytes |
| Source sha256 | `8ab6c6dec80aa0b951a246174488edb14d066a43014cbebf58ed234e23bca441` |

## Entry points

- `PublicWebsiteProvider` (public_class, line 53)

## Classes

- `PublicWebsiteProvider` (line 53) — inherits EmailDiscoveryProvider — Extract email addresses from company's public website.
  - methods: `__init__`, `discover`, `_get_candidate_pages`, `_extract_emails_from_page`, `_extract_emails_from_jsonld`, `_get_or_create_candidate`, `health_check`, `close`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__email_discovery__providers__base|apps/email_discovery/providers/base.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__providers__registry|apps/email_discovery/providers/registry.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

