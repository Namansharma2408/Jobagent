---
kind: source-module
source_path: apps/outreach/zero_shot_classifier.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: b2dc6d2125b7c25436341db98e4161a6f508929e802fa55b7c81c730933d5400
---

# apps/outreach/zero_shot_classifier.py

> Local pretrained zero-shot role classification for People Outreach. Uses an already-trained Hugging Face zero-shot model (default: ``facebook/bart-large-mnli``) through ``transformers.pipeline("zero-shot-classification", ...)``. Strict boundaries for this module: - No training, no fine-tuning, no dataset creation. - No OpenAI / Ollama / OpenRouter / Gemini / Groq / hosted-inference API. - No Play…

Generated structural note. Source file is authoritative: `apps/outreach/zero_shot_classifier.py` (sha256 `b2dc6d2125b7c254…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/zero_shot_classifier.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15696 bytes |
| Source sha256 | `b2dc6d2125b7c25436341db98e4161a6f508929e802fa55b7c81c730933d5400` |

## Entry points

- `zero_shot_enabled_default` (public_function, line 71)
- `zero_shot_model_name` (public_function, line 79)
- `zero_shot_min_score` (public_function, line 85)
- `zero_shot_min_margin` (public_function, line 89)
- `zero_shot_device_name` (public_function, line 93)
- `is_zero_shot_available` (public_function, line 142)
- `build_classification_text` (public_function, line 151)
- `ZeroShotPrediction` (public_class, line 182) — via `dataclass(frozen=True)`
- `ZeroShotRoleClassifier` (public_class, line 203)
- `get_zero_shot_classifier` (public_function, line 360)
- `reset_zero_shot_classifier` (public_function, line 382)
- `self_test` (public_function, line 402)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `ZeroShotPrediction` (line 182) — Top-label zero-shot result (model scores, not calibrated).
  - methods: `key`, `margin`
- `ZeroShotRoleClassifier` (line 203) — Thin wrapper around a lazily-loaded HF zero-shot pipeline. ``pipeline_factory`` is injectable for unit tests so no model download is ever required to exercise this class.
  - methods: `__init__`, `model_name`, `hypothesis_template`, `_resolve_device`, `_under_pytest_without_opt_in`, `_ensure_pipeline`, `classify`

## Functions

- `_env_float(name: str, default: float)` (line 60)
- `zero_shot_enabled_default()` (line 71) — Whether zero-shot fallback is enabled (default True, People only).
- `zero_shot_model_name()` (line 79)
- `zero_shot_min_score()` (line 85)
- `zero_shot_min_margin()` (line 89)
- `zero_shot_device_name()` (line 93)
- `is_zero_shot_available()` (line 142) — True when the transformers pipeline factory is importable.
- `build_classification_text(title: str='', headline: str='', company_name: str='', max_chars: int=ZERO_SHOT_MAX_TEXT_CHARS)` (line 151) — Build one controlled classification text (current-role dominant). Only includes fields that actually exist; never invents information.
- `get_zero_shot_classifier(model_name: str | None=None, device: str | None=None)` (line 360) — Return the shared classifier (created once, then reused).
- `reset_zero_shot_classifier()` (line 382) — Drop the shared instance (for tests).
- `self_test()` (line 402) — Load the real model and classify fixed examples. Returns exit code.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `PEOPLE_ZERO_SHOT_ALLOW_REAL_MODEL`
- `PEOPLE_ZERO_SHOT_DEVICE`
- `PEOPLE_ZERO_SHOT_ENABLED`
- `PEOPLE_ZERO_SHOT_MODEL`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

