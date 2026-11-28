---
kind: source-module
source_path: apps/forms/scanner.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: c654d67e95d4d29bc5c905fce54739ca6eccc11784d22af37fd0034dbad9e17e
---

# apps/forms/scanner.py

Generated structural note. Source file is authoritative: `apps/forms/scanner.py` (sha256 `c654d67e95d4d29b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/scanner.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 75690 bytes |
| Source sha256 | `c654d67e95d4d29bc5c905fce54739ca6eccc11784d22af37fd0034dbad9e17e` |

## Entry points

- `classify_frame_url` (public_function, line 34)
- `count_frame_controls` (public_function, line 1020)
- `frame_provenance` (public_function, line 1029)
- `find_application_frame` (public_function, line 1048)
- `scan_frame` (public_function, line 1080)
- `scan_page` (public_function, line 1923)
- `snapshot` (public_function, line 2135)
- `summarize` (public_function, line 2164)
- `describe` (public_function, line 2189)
- `FormScanner` (public_class, line 2223)

## Classes

- `FormScanner` (line 2223)
  - methods: `__init__`, `scan`, `scan_with_hints`, `get_scan_count`, `get_snapshot_count`, `reset_counts`

## Functions

- `classify_frame_url(url: str)` (line 34) — Classify a frame URL as 'challenge' | 'empty' | 'candidate'. Pure string function — trivially unit-testable without a browser.
- `_safe_attr(locator: Locator, name: str)` (line 388)
- `_is_visible(locator: Locator)` (line 397)
- `_is_enabled(locator: Locator)` (line 404)
- `_input_type(locator: Locator)` (line 411)
- `_tag_name(locator: Locator)` (line 415)
- `_effective_value(locator: Locator, kind: FieldKind)` (line 426)
- `_outer_html(locator: Locator)` (line 455)
- `_question_from_locator(page: Page, locator: Locator)` (line 464) — Resolve the semantic question for a live control.
- `_question_context(page: Page, locator: Locator)` (line 606)
- `_required(page: Page, locator: Locator, question: str, context: str)` (line 638)
- `_kind(locator: Locator)` (line 735)
- `_css_escape(value: str)` (line 782)
- `_locator_spec(locator: Locator, kind: FieldKind)` (line 786)
- `_options_for_select(locator: Locator)` (line 841)
- `_has_page_evaluate(page: Page)` (line 884)
- `_document_scope_extract(page: Page)` (line 888) — Run the bulk extractor over the whole document explicitly. Passing ``document.documentElement`` as the scope root disables the in-JS "last visible dialog" auto-scope. This is the shared document-scop…
- `_parse_bulk_raw(raw: object)` (line 899) — Split a bulk-extract payload into (items, scoped flag).
- `_bulk_extract(page: Page, timing_ctx: TimingContext | None=None)` (line 910) — Single browser round-trip returning raw metadata for all controls. Returns None when the page does not support evaluate (e.g. test fakes) so callers fall back to the legacy per-field path. Scope poli…
- `count_frame_controls(frame: Frame)` (line 1020) — Bounded control count for one frame (-1 when inaccessible).
- `frame_provenance(frame: Frame)` (line 1029) — Origin/host/name provenance for diagnostics (no content).
- `find_application_frame(page: Page)` (line 1048) — Return the richest non-challenge frame, or None. Challenge/CAPTCHA frames (hcaptcha/recaptcha/...) are excluded by URL classification and can never be selected. Main-page forms are NOT handled here —…
- `scan_frame(frame: Frame, timing_ctx: TimingContext | None=None)` (line 1080) — Scan an iframe-hosted application form (Phase 1). Uses the shared bulk extractor + normalizer so frame fields get the same label/required/kind/question treatment as main-page fields. Frame provenance…
- `_lightweight_signature(page: Page)` (line 1120)
- `_kind_from_meta(meta: dict)` (line 1138)
- `_question_from_meta(meta: dict)` (line 1174)
- `_context_from_meta(meta: dict)` (line 1194)
- `_required_from_meta(meta: dict, question: str, context: str)` (line 1206)
- `_locator_spec_from_meta(meta: dict, kind: FieldKind)` (line 1236)
- `_options_from_meta(meta: dict)` (line 1265)
- `_field_from_meta(meta: dict, group_id: str='')` (line 1283)
- `_fields_from_bulk_metadata(items: list[dict], timing_ctx: TimingContext | None=None)` (line 1356)
- `_volatile_id_pattern()` (line 1474)
- `_stable_name(name: str, element_id: str)` (line 1488) — Strip volatile framework IDs so field identity survives rerenders. Keeps the full stable name otherwise — including numeric suffixes (`phone2`), which distinguish genuinely repeated fields. Only fram…
- `_field_id(kind: FieldKind, question: str, name: str, element_id: str, group_id: str='')` (line 1505)
- `_live_field(page: Page, locator: Locator, *, question: str | None=None, group_id: str='', options: list[FormOption] | None=None, checked: bool | None=None)` (line 1544)
- `_scan_radio_groups(page: Page)` (line 1700)
- `_build_dom_order_map(page: Page)` (line 1854) — Build a map from locator CSS selector to DOM index in a single query. This avoids performing querySelectorAll once per field.
- `_get_dom_index(field: FormField, order_map: dict[str, int])` (line 1909) — Get DOM index from precomputed map.
- `scan_page(page: Page, timing_ctx: TimingContext | None=None)` (line 1923) — Scan a page for form fields. Bulk-first: ONE page.evaluate returns metadata for all controls; Python builds Field objects without further browser trips. Falls back to the legacy per-field path when e…
- `_legacy_scan_page(page: Page, timing_ctx: TimingContext | None=None)` (line 1973)
- `_signature(fields: Iterable[FormField])` (line 2095) — Structural form signature. Covers identity/kind/required/visibility/enabled/checked state and option shape — but NOT field values, so ordinary typing does not read as a structural DOM mutation (no fi…
- `snapshot(page: Page, timing_ctx: TimingContext | None=None)` (line 2135)
- `summarize(snapshot: FormSnapshot)` (line 2164) — Structured per-kind/required breakdown for diagnostics. Contains counts and question shapes only — never field values.
- `describe(snapshot: FormSnapshot)` (line 2189) — One-line human-readable form structure summary.

## Imports (first-party)

- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__exploration__iframe_scan|apps/applications/exploration/iframe_scan.py]] — evidence: `static_import`
- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__harvest|apps/applications/harvest.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__browser__dom|apps/browser/dom.py]] — evidence: `static_import`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

