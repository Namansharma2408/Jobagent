---
kind: source-module
source_path: apps/company_intel/sources/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: d118baaa903863437abddbcee0cea00de1359ba1878926abc88008f4bb81ea32
---

# apps/company_intel/sources/__init__.py

Generated structural note. Source file is authoritative: `apps/company_intel/sources/__init__.py` (sha256 `d118baaa90386343…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/__init__.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 474 bytes |
| Source sha256 | `d118baaa903863437abddbcee0cea00de1359ba1878926abc88008f4bb81ea32` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`

## Dependents

- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

