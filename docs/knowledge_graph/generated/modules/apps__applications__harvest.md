---
kind: source-module
source_path: apps/applications/harvest.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 7e10d65a0f7190e8a172cb15b87d6cfbc483054283c7497ebb2731380f126856
---

# apps/applications/harvest.py

> Read-only harvesting of unresolved questions from needs_review applications. Pipeline: find all applications with status 'needs_review' -> optionally open each application page in a persistent browser -> extract unresolved / manual-review form fields -> merge with persisted telemetry (knowledge.unknown_questions, data/pending_questions.jsonl, application notes) -> normalize, deduplicate (question…

Generated structural note. Source file is authoritative: `apps/applications/harvest.py` (sha256 `7e10d65a0f7190e8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/harvest.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 36352 bytes |
| Source sha256 | `7e10d65a0f7190e8a172cb15b87d6cfbc483054283c7497ebb2731380f126856` |

## Entry points

- `harvest_mode_enabled` (public_function, line 56)
- `normalize_question` (public_function, line 111)
- `normalize_options` (public_function, line 129)
- `classify_category` (public_function, line 142)
- `classify_scope` (public_function, line 151)
- `priority_for` (public_function, line 159)
- `variant_key` (public_function, line 169)
- `QuestionRecord` (public_class, line 175) — via `dataclass`
- `query_needs_review` (public_function, line 210)
- `load_unknown_questions` (public_function, line 228)
- `load_pending_questions` (public_function, line 236)
- `harvest_application_browser` (public_function, line 379)
- `aggregate` (public_function, line 433)
- `merge_variants_by_question` (public_function, line 497)
- `build_report` (public_function, line 530)
- `write_outputs` (public_function, line 607)
- `run_harvest` (public_function, line 648)

## Classes

- `QuestionRecord` (line 175)
  - methods: `to_dict`

## Functions

- `harvest_mode_enabled()` (line 56)
- `_emit(event: str, counters: dict[str, int], **fields: Any)` (line 60)
- `normalize_question(text: str | None)` (line 111)
- `normalize_options(options: Iterable[Any])` (line 129)
- `classify_category(question: str)` (line 142)
- `classify_scope(question: str)` (line 151)
- `priority_for(frequency: int)` (line 159)
- `variant_key(normalized_question: str, field_kind: str, options: list[str])` (line 169)
- `query_needs_review(db_path: str=DB_PATH)` (line 210)
- `load_unknown_questions(knowledge_path: str=KNOWLEDGE_PATH)` (line 228)
- `load_pending_questions(path: str=PENDING_QUESTIONS_PATH)` (line 236)
- `_reason_lookup()` (line 252) — Map normalized question -> observed resolver reasons.
- `_unknown_meta(knowledge: str=KNOWLEDGE_PATH)` (line 276)
- `_guard_action(label: str, app: dict[str, Any])` (line 309) — Return True when the label looks like a destructive action; log it.
- `_harvest_page_fields(page: Any, app: dict[str, Any], scanner: Any)` (line 321)
- `harvest_application_browser(app: dict[str, Any], page: Any, scanner: Any, counters: dict[str, int])` (line 379) — Open one application URL read-only and extract unresolved fields.
- `aggregate(records: list[QuestionRecord])` (line 433)
- `merge_variants_by_question(variants: list[dict[str, Any]])` (line 497) — Group option-variants under a single question for the report.
- `build_report(grouped: list[dict[str, Any]], counters: dict[str, int], total_apps: int, processed: int, failed: int)` (line 530)
- `write_outputs(records: list[QuestionRecord], variants: list[dict[str, Any]], grouped: list[dict[str, Any]], counters: dict[str, int], output_dir: str, total_apps: int, processed: int, failed: int)` (line 607)
- `run_harvest(limit: int | None=None, output_dir: str=DEFAULT_OUTPUT_DIR, use_browser: bool=True, headless: bool=True, db_path: str=DB_PATH, records_path: str | None=None)` (line 648)

## Imports (first-party)

- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__harvest_needs_review|apps/applications/management/commands/harvest_needs_review.py]] — evidence: `static_import`
- [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]] — evidence: `static_import`

## Related tests

- [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

