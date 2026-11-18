---
kind: source-module
source_path: apps/email_discovery/core/domain_memory.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 583fea0fc75e7975630440da86f7c932a9b4861c5c14c376b370368f5b3b36c3
---

# apps/email_discovery/core/domain_memory.py

> Per-domain memory: MX hosts, learned pattern, catch-all flag, verified emails. Adapted from OpenEnrich `src/core/domains.ts` for Django ORM persistence.

Generated structural note. Source file is authoritative: `apps/email_discovery/core/domain_memory.py` (sha256 `583fea0fc75e7975…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/domain_memory.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4216 bytes |
| Source sha256 | `583fea0fc75e7975630440da86f7c932a9b4861c5c14c376b370368f5b3b36c3` |

## Entry points

- `DomainFact` (public_class, line 18) — via `dataclass`
- `DomainMemory` (public_class, line 52)
- `build_domain_memory_from_company` (public_function, line 96)

## Classes

- `DomainFact` (line 18) — What we know about a domain's email infrastructure.
  - methods: `is_fresh`, `to_signals`
- `DomainMemory` (line 52) — In-memory cache backed by Django ORM for domain intelligence.
  - methods: `__init__`, `get`, `patch`, `learn_from_email`, `clear`

## Functions

- `build_domain_memory_from_company(company: 'Company')` (line 96) — Build DomainMemory from persisted company patterns and verification results.

## Imports (first-party)

- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_verification|apps/email_discovery/tests/test_verification.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

