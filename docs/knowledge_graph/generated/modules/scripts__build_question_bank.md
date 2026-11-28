---
kind: source-module
source_path: scripts/build_question_bank.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 577aceaf535f8395e22a997d813dd0afe63ed856fc2b76aa2171ac72b63735e8
---

# scripts/build_question_bank.py

> Build a practical question bank from Greenhouse software/IT jobs. Pipeline: software_jobs.jsonl | v extract questions | v normalize text | v remove form/profile noise | v exact deduplication | v rule-based intent grouping | v semantic grouping for remaining questions | v canonical question bank | +--> questions.json +--> unanswered.json +--> report.json Designed for ~90% practical coverage rather…

Generated structural note. Source file is authoritative: `scripts/build_question_bank.py` (sha256 `577aceaf535f8395…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/build_question_bank.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 45258 bytes |
| Source sha256 | `577aceaf535f8395e22a997d813dd0afe63ed856fc2b76aa2171ac72b63735e8` |

## Entry points

- `QuestionOccurrence` (public_class, line 408) — via `dataclass`
- `QuestionGroup` (public_class, line 422) — via `dataclass`
- `normalize_text` (public_function, line 437)
- `clean_display_question` (public_function, line 487)
- `question_hash` (public_function, line 501)
- `is_noise_question` (public_function, line 511)
- `detect_category` (public_function, line 535)
- `extract_keywords` (public_function, line 590)
- `iter_jsonl` (public_function, line 621)
- `extract_questions` (public_function, line 657)
- `exact_deduplicate` (public_function, line 834)
- `extract_technology` (public_function, line 875)
- `semantic_signature` (public_function, line 922)
- `can_rule_group` (public_function, line 937)
- `OllamaEmbedder` (public_class, line 981)
- `cosine_similarity` (public_function, line 1053)
- `semantic_group` (public_function, line 1089)
- `finalize_groups` (public_function, line 1240)
- `load_knowledge` (public_function, line 1383)
- `knowledge_text` (public_function, line 1435)
- `match_knowledge` (public_function, line 1459)
- `build_report` (public_function, line 1568)
- `write_json` (public_function, line 1670)
- `main` (public_function, line 1697)
- `__main__` (script, line 1) — via `__main__`

## Classes

- `QuestionOccurrence` (line 408)
- `QuestionGroup` (line 422)
- `OllamaEmbedder` (line 981)
  - methods: `__init__`, `embed`

## Functions

- `normalize_text(text: Any)` (line 437)
- `clean_display_question(text: str)` (line 487)
- `question_hash(text: str)` (line 501)
- `is_noise_question(text: str)` (line 511)
- `detect_category(question: str)` (line 535)
- `extract_keywords(questions: Iterable[str])` (line 590)
- `iter_jsonl(path: Path)` (line 621)
- `extract_questions(path: Path)` (line 657)
- `exact_deduplicate(occurrences: list[QuestionOccurrence])` (line 834)
- `extract_technology(text: str)` (line 875)
- `semantic_signature(question: str)` (line 922)
- `can_rule_group(a: QuestionGroup, b: QuestionGroup)` (line 937)
- `cosine_similarity(a: list[float], b: list[float])` (line 1053)
- `semantic_group(groups: dict[str, QuestionGroup], embedder: Optional[OllamaEmbedder], threshold: float)` (line 1089)
- `finalize_groups(groups: list[QuestionGroup])` (line 1240)
- `load_knowledge(path: Optional[Path])` (line 1383)
- `knowledge_text(entry: Any)` (line 1435)
- `match_knowledge(questions: list[dict[str, Any]], knowledge: dict[str, Any])` (line 1459)
- `build_report(extraction_stats: dict[str, int], questions: list[dict[str, Any]], matched: int, semantic_enabled: bool)` (line 1568)
- `write_json(path: Path, data: Any)` (line 1670)
- `main()` (line 1697)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `name_heuristic`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

