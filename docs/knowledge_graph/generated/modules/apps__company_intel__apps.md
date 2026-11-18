---
kind: source-module
source_path: apps/company_intel/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: b29736c51a0e067ad235931c2d3e368fcfcd2a361c339a5bbb680a4f67679e44
---

# apps/company_intel/apps.py

Generated structural note. Source file is authoritative: `apps/company_intel/apps.py` (sha256 `b29736c51a0e067a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/apps.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 204 bytes |
| Source sha256 | `b29736c51a0e067ad235931c2d3e368fcfcd2a361c339a5bbb680a4f67679e44` |

## Entry points

- `CompanyIntelConfig` (public_class, line 4)
- `company_intel` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `CompanyIntelConfig` (line 4) — inherits AppConfig

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

