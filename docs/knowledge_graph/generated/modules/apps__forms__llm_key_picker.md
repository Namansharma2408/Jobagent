---
kind: source-module
source_path: apps/forms/llm_key_picker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 7a497ed3998e96376630b456879d338f13c303df19202ef335db4e183924550f
---

# apps/forms/llm_key_picker.py

> Optional local-LLM fact-key picker (opt-in). When neither the deterministic resolver nor ``apps.forms.intents`` can answer a field, a local model (Ollama) may *point at* one of the applicant's existing fact keys. The model never writes the value: the value is read from the fact store and validated here, so the worst case is a wrong pointer, which the type checks below are designed to catch. Disab…

Generated structural note. Source file is authoritative: `apps/forms/llm_key_picker.py` (sha256 `7a497ed3998e9637…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/llm_key_picker.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12530 bytes |
| Source sha256 | `7a497ed3998e96376630b456879d338f13c303df19202ef335db4e183924550f` |

## Entry points

- `primary_failed` (public_function, line 67)
- `reset_primary_failure` (public_function, line 72)
- `KeyPick` (public_class, line 80) — via `dataclass(frozen=True)`
- `load_settings` (public_function, line 87)
- `LLMKeyPicker` (public_class, line 155)

## Classes

- `KeyPick` (line 80)
- `LLMKeyPicker` (line 155) — Ask a local model which fact key answers a question.
  - methods: `__init__`, `enabled`, `_http`, `_primary_transport`, `_ask`, `keys`, `pick`, `_pick`, `_willing`

## Functions

- `primary_failed()` (line 67) — Why the primary provider failed in this process, or None.
- `reset_primary_failure()` (line 72)
- `load_settings(path: Path | None=None)` (line 87)
- `_is_number(text: str)` (line 105)
- `_compatible(question: str, kind: str, options: list[str], value: Any)` (line 113) — Return the form-ready string for ``value`` or None if it does not fit.

## Imports (first-party)

- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `JOBAGENT_AUTOMATION_CONFIG`
- `JOBAGENT_LLM_KEY_PICKER`

Config/data paths:
- `config/automation.yaml`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

