---
kind: source-module
source_path: apps/llm/openrouter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 16fea5c214053c7effe57e19e5ae92bad8391bb915f2ac5ba39ee0626045d07d
---

# apps/llm/openrouter.py

> OpenRouter chat-completions provider. Single place in the codebase that talks to OpenRouter. All other callers (Wellfound answer generation, outreach drafting, ...) go through :class:`OpenRouterProvider` so key handling, retries, pacing and logging stay consistent. Contract: - API key is NEVER hardcoded. It comes from ``OPENROUTER_API_KEY`` (explicit ``api_key`` argument wins) and a missing key r…

Generated structural note. Source file is authoritative: `apps/llm/openrouter.py` (sha256 `16fea5c214053c7e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/openrouter.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16588 bytes |
| Source sha256 | `16fea5c214053c7effe57e19e5ae92bad8391bb915f2ac5ba39ee0626045d07d` |

## Entry points

- `OpenRouterError` (public_class, line 59)
- `OpenRouterProvider` (public_class, line 84)

## Classes

- `OpenRouterError` (line 59) — inherits RuntimeError — Typed OpenRouter failure with a machine-readable ``kind``.
  - methods: `__init__`
- `OpenRouterProvider` (line 84) — Thin, pacing-aware client for OpenRouter chat completions.
  - methods: `__init__`, `from_env`, `generate_text`, `generate_json`, `classify_error`, `_required_keys`, `_strip_fences`, `_validate_json`, `_headers`, `_payload`, `_pacing`, `_chat`

## Functions

- `_default_referer()` (line 76)
- `_default_title()` (line 80)

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `static_import`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `static_import`

## Related tests

- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `OPENROUTER_REFERER`
- `OPENROUTER_TITLE`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

