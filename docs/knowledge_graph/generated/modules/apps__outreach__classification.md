---
kind: source-module
source_path: apps/outreach/classification.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: c281baa027d0bccdc3f194e6ecee43e3048c5e706427831e08059119eb39b5ef
---

# apps/outreach/classification.py

> Deterministic, non-LLM role classification for the People Outreach pipeline. Campaign categories (exactly these five distinct values): ENGINEERING, FOUNDER, RECRUITING, EXCLUDED, UNKNOWN No LLM / API / embedding / model inference / network call happens here. Matching is purely rule-based and deterministic: same input => same output. Pipeline: 1. Normalize title/headline (case-insensitive, punctua…

Generated structural note. Source file is authoritative: `apps/outreach/classification.py` (sha256 `c281baa027d0bccd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/classification.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 91566 bytes |
| Source sha256 | `c281baa027d0bccdc3f194e6ecee43e3048c5e706427831e08059119eb39b5ef` |

## Entry points

- `RoleCategory` (public_class, line 81)
- `ClassificationMethod` (public_class, line 113)
- `RoleClassification` (public_class, line 132) — via `dataclass(frozen=True)`
- `normalize_role_text` (public_function, line 557)
- `extract_current_role` (public_function, line 914)
- `ClassificationMetrics` (public_class, line 1453) — via `dataclass`
- `get_classification_metrics` (public_function, line 1486)
- `reset_classification_metrics` (public_function, line 1500)
- `build_classification_text` (public_function, line 1527)
- `evidence_hash_for` (public_function, line 1553)
- `classify_role` (public_function, line 1936)
- `classify_title` (public_function, line 2500)
- `ProfileClassificationResult` (public_class, line 2511) — via `dataclass(frozen=True)`
- `classification_from_stored` (public_function, line 2521)
- `should_reuse_stored_classification` (public_function, line 2551)
- `classify_profile` (public_function, line 2584)

## Classes

- `RoleCategory` (line 81) — inherits str, Enum
  - methods: `_missing_`
- `ClassificationMethod` (line 113) — inherits str, Enum — How a persisted classification result was produced.
- `RoleClassification` (line 132)
- `ClassificationMetrics` (line 1453) — Process-wide classification counters (observability).
  - methods: `snapshot`
- `ProfileClassificationResult` (line 2511) — Outcome of a cache-aware :func:`classify_profile` call.

## Functions

- `_normalize(text: str)` (line 542)
- `normalize_role_text(text: str)` (line 557) — Deterministic headline/title normalizer reused by all rules. Lowercase, NFKC, whitespace-collapsed, common separators (| / - ; @ , parentheses etc.) mapped to spaces without destroying company contex…
- `_padded(text: str)` (line 568)
- `_contains_phrase(normalized_haystack: str, phrase: str)` (line 572) — Word-boundary phrase match on normalized text.
- `_find_first_phrase(normalized_haystack: str, phrases: tuple[str, ...])` (line 584) — Longest-first phrase search so 'senior software engineer' beats 'engineer'.
- `_get_spacy_nlp()` (line 603)
- `_get_spacy_matcher(name: str, phrases: tuple[str, ...])` (line 612)
- `_spacy_contains(nlp_doc, matcher)` (line 627)
- `_spacy_phrase_hit(category: str, current_segment: str)` (line 634) — Preferred phrase matcher when spaCy is installed; else False. The deterministic regex matcher below has identical semantics and is authoritative -- spaCy is an accelerator, never a decider.
- `_split_segments(text: str)` (line 688)
- `_is_historical_segment(segment: str)` (line 693)
- `_has_current_marker(segment: str)` (line 706)
- `_brand_token(company_name: str)` (line 713)
- `_company_tokens(company_name: str)` (line 743) — Distinctive normalized tokens for a company name.
- `_segment_mentions_company(segment: str, company_name: str)` (line 753) — True when the segment text mentions the target company.
- `_qualifier_matches_target(qualifier: str, company_name: str)` (line 769) — True when an explicit 'at/of/for/@ Company' names the target.
- `_extract_qualifier(segment: str, match_end: int)` (line 785)
- `_segment_has_role_evidence(segment: str)` (line 800) — True when the segment contains any ontology role phrase/token.
- `_segment_qualifier_mismatch_general(segment: str, company_name: str)` (line 827) — True when the segment's role qualifier names a different company. Generalizes the founder/exec gate to any role: 'CTO of Company A' is not current-CTO evidence for 'Company B'; 'Founder of Company A'…
- `_is_role_internal_qualifier(qualifier: str)` (line 906) — True when an 'of/at' qualifier is role wording, not a company.
- `extract_current_role(title: str, headline: str='', company_name: str='')` (line 914) — Return the most likely CURRENT role segment (deterministic). Rules: - The parsed ``title`` is the best current-role evidence; the full ``headline`` may mention prior employers / side ventures. - Spli…
- `_company_qualifier_mismatch(segment: str, pattern: re.Pattern, company_name: str)` (line 1031) — True when the segment names a DIFFERENT company than the target. Founder/exec/CTO signals must occur in the current role FOR the target company. ``Co-Founder of Black Crow AI`` is not a founder signa…
- `_detect_non_engineering_developer(norm: str)` (line 1056) — Return matched non-engineering developer phrase, if any.
- `_detect_founding_engineer(norm: str, raw_current: str)` (line 1063) — Return founding-engineer evidence or None (token-aware).
- `_detect_cto(raw_current: str, norm: str)` (line 1086) — Token-aware CTO detection (word boundaries, no substring collisions).
- `_signals(current: str)` (line 1101)
- `_build_signals(sig: dict[str, str | None], category: RoleCategory)` (line 1175) — Deterministic signal tuple for a classification (immutable order).
- `_seniority_signals(normalized_current: str)` (line 1243) — Staff/Principal/Senior/Engineer sub-signals (deterministic).
- `_fuzzy_fallback(normalized_current: str, raw_current: str)` (line 1286) — Return (category, matched_phrase, score) or None. Guards: short strings, ambiguous qualifiers, and weak-only text never fuzzy-match into a positive. Threshold is deliberately high.
- `_classifier_mode_default()` (line 1390) — Resolve the effective classifier mode (default: rules_only). Precedence: PEOPLE_CLASSIFIER_MODE, then the legacy PEOPLE_ZERO_SHOT_ENABLED flag (true opts INTO the model fallback), then the safe offli…
- `_resolve_classifier_mode(use_zero_shot: bool | None, classifier_mode: str | None)` (line 1425) — Resolve the effective classifier mode from args and environment.
- `get_classification_metrics()` (line 1486) — Return a snapshot of the process-wide classification counters.
- `reset_classification_metrics()` (line 1500) — Reset the process-wide classification counters (for tests/runs).
- `_metrics_record(*, duration_ns: int)` (line 1512)
- `_model_confidence(raw_confidence: float)` (line 1518) — Conservative application confidence from a model confidence.
- `build_classification_text(title: str='', headline: str='', company_name: str='', max_chars: int=1000)` (line 1527) — Build one controlled classification text (current-role dominant). Only includes fields that actually exist; never invents information.
- `evidence_hash_for(title: str, headline: str, company_name: str)` (line 1553) — Stable hash of the profile evidence used for classification. Used to detect changed evidence: when the hash differs from the persisted one the profile must be reclassified.
- `_map_local_model_prediction(pred: LocalModelPrediction, *, current: str, norm: str, company_name: str, min_confidence: float)` (line 1565) — Map a validated local-model prediction to a Classification or None. Returns None when the confidence is below the configurable threshold or a deterministic veto blocks promotion; the caller then keep…
- `_map_legacy_zs_prediction(pred, *, current: str, norm: str, company_name: str, min_score: float, min_margin: float)` (line 1678) — Map a legacy zero-shot-style prediction (label/key/score/margin). Retained for backward compatibility with injected test doubles that still produce the removed HF-style prediction objects.
- `_map_fallback_prediction(pred, *, current: str, norm: str, company_name: str, min_confidence: float | None, min_score: float, min_margin: float)` (line 1822) — Map any fallback prediction to a Classification (or None -> UNKNOWN). Handles both local-model predictions (category/confidence/evidence/ reason) and legacy zero-shot-style predictions (label/key/sco…
- `_maybe_fallback_classify(*, current: str, norm: str, headline: str, company_name: str, fallback: RoleClassification, mode: str, local_model_classifier=None, min_confidence: float | None=None, min_score: float=0.6, min_margin: float=0.1)` (line 1859) — Consult the optional fallback model, else return ``fallback``. Never invoked in ``rules_only`` mode. Never raises; every unavailable/weak/vetoed outcome keeps the deterministic ``fallback`` result un…
- `_bump_model_fallbacks()` (line 1911)
- `_bump_model_failures()` (line 1916)
- `_bump_rule_hit()` (line 1921)
- `_bump_unknown()` (line 1926)
- `classify_role(title: str, headline: str='', company_name: str='', *, use_zero_shot: bool | None=None, zero_shot_classifier=None, zero_shot_min_score: float | None=None, zero_shot_min_margin: float | None=None, classifier_mode: str | None=None, local_model_classifier=None, min_confidence: float | None=None)` (line 1936) — Classify a person's CURRENT role (deterministic rules first). Only the extracted current-role segment is used as positive evidence. Historical mentions (former/previously/ex-) elsewhere never promote…
- `_classify_role_impl(title: str, headline: str, company_name: str, *, mode: str, zero_shot_classifier=None, zero_shot_min_score: float | None=None, zero_shot_min_margin: float | None=None, local_model_classifier=None, min_confidence: float | None=None)` (line 1986) — Implementation of :func:`classify_role` (mode already resolved).
- `classify_title(title: str)` (line 2500)
- `classification_from_stored(stored: dict)` (line 2521) — Rebuild a RoleClassification from a stored candidate row. Returns None when the row has no usable classification. Never invents evidence: missing fields stay empty.
- `should_reuse_stored_classification(stored: dict | None, *, evidence_hash: str, classifier_version: str, mode: str)` (line 2551) — True when a persisted classification may be reused as-is. Reuse requires: a stored result, an unchanged evidence hash, a matching classifier version, and a compatible method. MANUAL results always wi…
- `classify_profile(title: str, headline: str='', company_name: str='', *, stored: dict | None=None, classifier_version: str | None=None, classifier_mode: str | None=None, local_model_classifier=None, min_confidence: float | None=None)` (line 2584) — Cache-aware classification for one profile. Reuses the persisted classification (``stored``) when the evidence hash and classifier version are unchanged; otherwise runs :func:`classify_role`. The cal…

## Imports (first-party)

- [[apps__outreach__local_model|apps/outreach/local_model.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `static_import`
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `static_import`
- [[tests__test_role_classification|tests/test_role_classification.py]] — evidence: `static_import`
- [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]] — evidence: `static_import`

## Related tests

- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `test_reference`
- [[tests__test_role_classification|tests/test_role_classification.py]] — evidence: `test_reference`
- [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `PEOPLE_CLASSIFIER_MODE`
- `PEOPLE_ZERO_SHOT_ENABLED`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

