---
kind: source-module
source_path: apps/outreach/local_model.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 8b0e1544394a5e75dc97b2264df61a1e42257419263cf8e36c0acaed258ea27c
---

# apps/outreach/local_model.py

> Optional local-model role classification fallback for People Outreach. Replaces the removed Hugging Face zero-shot classifier (``facebook/bart-large-mnli``). The deterministic rules in ``classification.py`` stay authoritative; this module is consulted ONLY when the rules cannot confidently classify a profile and the campaign opts into ``rules_then_local_model`` mode. Strict boundaries for this mo…

Generated structural note. Source file is authoritative: `apps/outreach/local_model.py` (sha256 `8b0e1544394a5e75…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/local_model.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14404 bytes |
| Source sha256 | `8b0e1544394a5e75dc97b2264df61a1e42257419263cf8e36c0acaed258ea27c` |

## Entry points

- `local_model_name` (public_function, line 122)
- `local_model_host` (public_function, line 126)
- `local_model_timeout_s` (public_function, line 130)
- `local_model_min_confidence` (public_function, line 134)
- `build_local_model_prompt` (public_function, line 140)
- `LocalModelPrediction` (public_class, line 151) — via `dataclass(frozen=True)`
- `normalize_model_category` (public_function, line 160)
- `parse_local_model_response` (public_function, line 174)
- `OllamaLocalModelClassifier` (public_class, line 252)
- `get_local_model_classifier` (public_function, line 388)
- `reset_local_model_classifier` (public_function, line 415)

## Classes

- `LocalModelPrediction` (line 151) — Validated local-model classification result.
- `OllamaLocalModelClassifier` (line 252) — Thin wrapper around a lazily-created Ollama client. ``client_factory`` is injectable for unit tests so no Ollama service is ever required to exercise this class.
  - methods: `__init__`, `model_name`, `host`, `_ensure_client`, `_note_failure`, `_note_success`, `classify`

## Functions

- `_env_str(name: str, default: str)` (line 104)
- `_env_float(name: str, default: float)` (line 111)
- `local_model_name()` (line 122)
- `local_model_host()` (line 126)
- `local_model_timeout_s()` (line 130)
- `local_model_min_confidence()` (line 134)
- `build_local_model_prompt(text: str)` (line 140) — Build the strict-JSON classification prompt for one profile.
- `normalize_model_category(raw: object)` (line 160) — Normalize a model category to a canonical campaign value (or None).
- `parse_local_model_response(raw: object)` (line 174) — Parse and validate the model's JSON text. None when unusable. Accepts only a JSON object with a valid category and a numeric confidence in [0, 1]; evidence/reason must be string-coercible.
- `_extract_response_text(response: object)` (line 236) — Pull the generated text out of an ollama generate response.
- `get_local_model_classifier(model_name: str | None=None, host: str | None=None, timeout_s: float | None=None)` (line 388) — Return the shared classifier (created once, then reused).
- `reset_local_model_classifier()` (line 415) — Drop the shared instance (for tests).

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `static_import`
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `static_import`

## Related tests

- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

