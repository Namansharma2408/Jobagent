---
kind: source-module
source_path: apps/forms/intents.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: b4c78f418c188f713c39821d1a8cf663b6325d0558bfcc21aa68ac47cb852f47
---

# apps/forms/intents.py

> Multilingual question-intent detection with fact-backed answers. This layer sits between the deterministic alias resolver (``apps.forms.resolver``) and human-in-the-loop. It recognises the *shape* of the everyday screening questions that the English-only alias tables miss — "wie viele jahre erfahrung haben sie mit: java?", "what is your ctc?", "quel est votre niveau en anglais ?" — and answers th…

Generated structural note. Source file is authoritative: `apps/forms/intents.py` (sha256 `b4c78f418c188f71…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/intents.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 41954 bytes |
| Source sha256 | `b4c78f418c188f713c39821d1a8cf663b6325d0558bfcc21aa68ac47cb852f47` |

## Entry points

- `fold` (public_function, line 40)
- `slot_key` (public_function, line 49)
- `Intent` (public_class, line 59) — via `dataclass(frozen=True)`
- `IntentAnswer` (public_class, line 82) — via `dataclass(frozen=True)`
- `classify` (public_function, line 314)
- `choose_numeric_option` (public_function, line 545)
- `level_rank` (public_function, line 574)
- `choose_level_option` (public_function, line 582)
- `resolve` (public_function, line 629)
- `human_only_reason` (public_function, line 868)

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
- `_country_in(text: str)` (line 297) — Country a question names (``authorized to work in the UK?``).
- `classify(question: str, kind: str='', options: Iterable[str]=())` (line 314) — Return the intent of a screening question, or None when unsure.
- `_to_number(value: Any)` (line 478)
- `_format_number(value: float, *, integer: bool)` (line 492)
- `_first(lookup: Lookup, keys: Iterable[str])` (line 500)
- `_skill_years_from_map(years_map: Any, slot: str)` (line 512)
- `_option_range(label: str)` (line 529)
- `choose_numeric_option(value: float, options: list[str])` (line 545) — Pick the option whose numeric range contains ``value``.
- `level_rank(text: str)` (line 574)
- `choose_level_option(level_text: str, options: list[str])` (line 582)
- `_years_answer(years: float, kind: str, options: list[str], text: str)` (line 602)
- `_yes_no(yes: bool, kind: str, options: list[str])` (line 617)
- `resolve(question: str, *, kind: str='', options: Iterable[str]=(), lookup: Lookup, intent: Intent | None=None)` (line 629) — Answer ``question`` from facts via ``lookup(key)``, or return None.
- `human_only_reason(question: str, kind: str='')` (line 868) — Why no automatic layer may answer this question, or None. Used to stop the legacy alias resolver from filling a value that the question's qualifier makes untrue: an INR CTC for a EUR/USD/AUD or hourl…

## Imports (first-party)

- [[apps__applications__job_policy|apps/applications/job_policy.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__archive_old_applications|apps/applications/management/commands/archive_old_applications.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]] — evidence: `static_import`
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

