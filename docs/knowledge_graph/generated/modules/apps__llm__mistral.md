---
kind: source-module
source_path: apps/llm/mistral.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 31ab00d39d71ed7995f01e88ea7b5e5306a4108529eb995423b803a5d8c4a00e
---

# apps/llm/mistral.py

> Mistral chat-completions provider. Single place in the codebase that talks to Mistral. All other callers (Wellfound answer generation, outreach drafting, ...) go through :class:`MistralProvider` so key handling, retries and logging stay consistent. Contract: - API key comes from ``MISTRAL_API_KEY`` (environment variable; never hardcoded). - Model comes from ``MISTRAL_MODEL`` with a sane public de…

Generated structural note. Source file is authoritative: `apps/llm/mistral.py` (sha256 `31ab00d39d71ed79…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/mistral.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15475 bytes |
| Source sha256 | `31ab00d39d71ed7995f01e88ea7b5e5306a4108529eb995423b803a5d8c4a00e` |

## Entry points

- `MistralError` (public_class, line 52)
- `MistralProvider` (public_class, line 73)

## Classes

- `MistralError` (line 52) — inherits RuntimeError — Typed Mistral failure with a machine-readable ``kind``.
  - methods: `__init__`
- `MistralProvider` (line 73) — Thin, pacing-aware client for Mistral chat completions.
  - methods: `__init__`, `from_env`, `generate_text`, `generate_json`, `classify_error`, `_required_keys`, `_strip_fences`, `_validate_json`, `_headers`, `_payload`, `_pacing`, `_chat`

## Functions

- `_default_title()` (line 69)

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `static_import`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]] — evidence: `static_import`
- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__wellfound_dom_run|scripts/wellfound_dom_run.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `MISTRAL_API_KEY`
- `MISTRAL_MODEL`
- `MISTRAL_TITLE`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

