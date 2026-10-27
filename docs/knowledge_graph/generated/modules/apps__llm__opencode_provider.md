---
kind: source-module
source_path: apps/llm/opencode_provider.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 04d9a002f299ad4ab83d294b05b5035bac944f73530170e486e23bdc601065cd
---

# apps/llm/opencode_provider.py

> OpenCode CLI provider (last-resort fallback for answer generation). Single place in the codebase that talks to the ``opencode`` CLI. It is used only when the primary providers (Mistral, then OpenRouter) are unreachable, and only via explicit selection in the live dry-run runner — never silently. Contract: - Binary comes from ``OPENCODE_BIN`` (default: ``opencode`` on PATH). - Model comes from ``O…

Generated structural note. Source file is authoritative: `apps/llm/opencode_provider.py` (sha256 `04d9a002f299ad4a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/opencode_provider.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7823 bytes |
| Source sha256 | `04d9a002f299ad4ab83d294b05b5035bac944f73530170e486e23bdc601065cd` |

## Entry points

- `OpenCodeError` (public_class, line 46)
- `OpenCodeProvider` (public_class, line 73)

## Classes

- `OpenCodeError` (line 46) — inherits RuntimeError — Typed OpenCode CLI failure with a machine-readable ``kind``.
  - methods: `__init__`
- `OpenCodeProvider` (line 73) — Thin client for ``opencode run`` used for answer drafting.
  - methods: `__init__`, `from_env`, `classify_error`, `generate_text`, `generate_json`

## Functions

- `_strip_progress(output: str)` (line 63) — Remove ANSI codes and ``> ...`` progress lines from CLI output.

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `static_import`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `static_import`

## Dependents

- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `static_import`

## Related tests

- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `OPENCODE_BIN`
- `OPENCODE_MODEL`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

