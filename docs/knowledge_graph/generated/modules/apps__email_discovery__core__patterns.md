---
kind: source-module
source_path: apps/email_discovery/core/patterns.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 46d12661f2a1e7f65ef2a413304497cdb6f0263edcfbc8208061f630d5a1e092
---

# apps/email_discovery/core/patterns.py

> Per-domain email *pattern learning* — the deliverability flywheel. Every time a ground-truth email turns up for a domain (a company site page, a public commit, an SMTP-verified hit), we infer the company's local-part *shape* and remember it. The next person we resolve at that domain inherits the learned pattern, so a single observation upgrades every future guess from a shot in the dark to a near…

Generated structural note. Source file is authoritative: `apps/email_discovery/core/patterns.py` (sha256 `46d12661f2a1e7f6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/patterns.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4790 bytes |
| Source sha256 | `46d12661f2a1e7f65ef2a413304497cdb6f0263edcfbc8208061f630d5a1e092` |

## Entry points

- `derive_pattern` (public_function, line 28)
- `learn_from_email` (public_function, line 51)
- `learned_candidates` (public_function, line 92)
- `matches_learned` (public_function, line 116)
- `get_domain_patterns` (public_function, line 124)

## Classes

- None.

## Functions

- `derive_pattern(local_part: str, full_name: str)` (line 28) — Infer which template produced ``local_part`` for ``full_name``. e.g. ``derive_pattern("ada.lovelace", "Ada Lovelace")`` -> ``"{first}.{last}"``. Returns the most specific matching template, or None i…
- `learn_from_email(company, domain: str, email: str, full_name: str)` (line 51) — Derive a pattern from a real ``email`` for ``full_name`` and persist it. Returns the learned pattern (or None). Skips free/personal providers, where a local-part shape says nothing about anyone else.
- `learned_candidates(company, full_name: str, domain: str)` (line 92) — Emails for ``full_name`` built from patterns already learned for ``domain``. Strongest-supported pattern first. Empty if nothing learned (or no company).
- `matches_learned(company, email: str, full_name: str)` (line 116) — True if ``email`` is exactly what a learned pattern for its domain predicts.
- `get_domain_patterns(company)` (line 124) — Get all learned patterns for a company's domains as dicts.

## Imports (first-party)

- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_patterns|apps/email_discovery/tests/test_patterns.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

