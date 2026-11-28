---
kind: source-module
source_path: apps/forms/intents.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 7a903b62682e393e7eef9f0019544ab35d9d9f6743d87ee5205669a97a310119
---

# apps/forms/intents.py

> Multilingual question-intent detection with fact-backed answers. This layer sits between the deterministic alias resolver (``apps.forms.resolver``) and human-in-the-loop. It recognises the *shape* of the everyday screening questions that the English-only alias tables miss — "wie viele jahre erfahrung haben sie mit: java?", "what is your ctc?", "quel est votre niveau en anglais ?" — and answers th…

Generated structural note. Source file is authoritative: `apps/forms/intents.py` (sha256 `7a903b62682e393e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/intents.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 33007 bytes |
| Source sha256 | `7a903b62682e393e7eef9f0019544ab35d9d9f6743d87ee5205669a97a310119` |

## Entry points

- `fold` (public_function, line 40)
- `slot_key` (public_function, line 49)
- `Intent` (public_class, line 59) — via `dataclass(frozen=True)`
- `IntentAnswer` (public_class, line 82) — via `dataclass(frozen=True)`
- `classify` (public_function, line 269)
- `choose_numeric_option` (public_function, line 473)
- `level_rank` (public_function, line 502)
- `choose_level_option` (public_function, line 510)
- `resolve` (public_function, line 538)
- `human_only_reason` (public_function, line 706)

## Classes

- `Intent` (line 59)
  - methods: `memory_key`
- `IntentAnswer` (line 82)

## Functions

- `fold(text: object)` (line 40) — Lowercase, strip accents (é -> e, ü -> u), keep CJK, collapse spaces.
- `slot_key(text: object)` (line 49) — Stable key for a skill/domain/language slot: alnum plus '+' and '#'.
- `_clean_slot(raw: str)` (line 220)
- `_language_in(text: str)` (line 252)
- `_scale_in(text: str)` (line 260)
- `classify(question: str, kind: str='', options: Iterable[str]=())` (line 269) — Return the intent of a screening question, or None when unsure.
- `_to_number(value: Any)` (line 406)
- `_format_number(value: float, *, integer: bool)` (line 420)
- `_first(lookup: Lookup, keys: Iterable[str])` (line 428)
- `_skill_years_from_map(years_map: Any, slot: str)` (line 440)
- `_option_range(label: str)` (line 457)
- `choose_numeric_option(value: float, options: list[str])` (line 473) — Pick the option whose numeric range contains ``value``.
- `level_rank(text: str)` (line 502)
- `choose_level_option(level_text: str, options: list[str])` (line 510)
- `_years_answer(years: float, kind: str, options: list[str], text: str)` (line 530)
- `resolve(question: str, *, kind: str='', options: Iterable[str]=(), lookup: Lookup, intent: Intent | None=None)` (line 538) — Answer ``question`` from facts via ``lookup(key)``, or return None.
- `human_only_reason(question: str, kind: str='')` (line 706) — Why no automatic layer may answer this question, or None. Used to stop the legacy alias resolver from filling a value that the question's qualifier makes untrue: an INR CTC for a EUR/USD/AUD or hourl…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

