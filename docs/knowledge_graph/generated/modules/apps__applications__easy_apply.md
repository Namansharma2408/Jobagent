---
kind: source-module
source_path: apps/applications/easy_apply.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: a6c28c6973f6ba94af0da26cb767b45823e0f82acac4e4eded05d5dfaf6db408
---

# apps/applications/easy_apply.py

Generated structural note. Source file is authoritative: `apps/applications/easy_apply.py` (sha256 `a6c28c6973f6ba94…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/easy_apply.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 60987 bytes |
| Source sha256 | `a6c28c6973f6ba94af0da26cb767b45823e0f82acac4e4eded05d5dfaf6db408` |

## Entry points

- `EasyApplyResult` (public_class, line 25) — via `dataclass`
- `FormState` (public_class, line 38) — via `dataclass`
- `security_check` (public_function, line 124)
- `get_open_dialog` (public_function, line 250)
- `detect_application_state` (public_function, line 307)
- `find_apply_control` (public_function, line 506)
- `open_easy_apply` (public_function, line 624)
- `inspect_application_form` (public_function, line 858)
- `get_form_fields` (public_function, line 924)
- `find_next_button` (public_function, line 1284)
- `find_review_button` (public_function, line 1319)
- `find_submit_button` (public_function, line 1569)
- `find_submit_button_with_evidence` (public_function, line 1668)
- `submit_application` (public_function, line 2018)
- `click_easy_apply` (public_function, line 2179)
- `is_review_page` (public_function, line 2205)
- `is_easy_apply_dialog_open` (public_function, line 2267)
- `debug_application_dialog` (public_function, line 2286)

## Classes

- `EasyApplyResult` (line 25)
  - methods: `__post_init__`
- `FormState` (line 38)

## Functions

- `_contains_security_text(text: str)` (line 79)
- `_has_challenge_content(page: Page)` (line 88) — Check for actual challenge content on the page.
- `security_check(page: Page)` (line 124) — Return True when a security/challenge page appears. This is intentionally conservative enough to avoid interacting with a page that may require manual intervention.
- `_dialog_text(dialog: Locator)` (line 182)
- `_looks_like_application_dialog(dialog: Locator)` (line 193) — Determine whether a visible dialog looks like an application dialog rather than an unrelated LinkedIn modal. We do not require one exact LinkedIn phrase because LinkedIn's wording and DOM change freq…
- `get_open_dialog(page: Page)` (line 250) — Return the active visible Easy Apply/application dialog. IMPORTANT: All application interaction should be scoped to this locator. Never use page.locator(...) for Next/Review/Submit after the applicat…
- `detect_application_state(page)` (line 307) — Detect the current Easy Apply workflow state conservatively. Returns: "submitted" "review" "application_form" "not_open" "unknown"
- `_get_exact_apply_candidates(page: Page)` (line 387) — Find visible candidate elements for the Easy Apply control. This function is only used before the application dialog opens. Matches: - Buttons/anchors/role=button with exact inner text "Apply" or "Ea…
- `_clickable_ancestor(element: Locator)` (line 460) — Walk from a text element to its nearest clickable ancestor. Supports: button a [role=button] [role=link] [role=menuitem]
- `find_apply_control(page: Page)` (line 506) — Find the actual clickable LinkedIn Apply / Easy Apply control. This function is intentionally tolerant because LinkedIn can render the control as a button, role=button, link, or clickable element con…
- `open_easy_apply(page: Page)` (line 624) — Click LinkedIn's Easy Apply control. This function only opens the application dialog. It does not fill the form.
- `inspect_application_form(page: Page)` (line 858) — Inspect ONLY the active Easy Apply dialog.
- `get_form_fields(page: Page)` (line 924) — Extract useful metadata from the current application form. Only the active application dialog is inspected.
- `_normalize_text(value: object)` (line 1040)
- `_find_clickable_text_control(root: Locator, texts: tuple[str, ...], *, exact: bool=True)` (line 1050) — Find a visible, enabled clickable control inside the active Easy Apply dialog. Optimized for LinkedIn: - Prefer button / role=button. - Avoid scanning every div/span unless necessary. - Never wait fo…
- `_get_application_dialog_or_log(page: Page)` (line 1264)
- `find_next_button(page: Page)` (line 1284)
- `find_review_button(page)` (line 1319) — Find the application workflow's Review control. Only exact review-navigation labels are accepted. Generic substring matching is intentionally avoided because unrelated controls such as "Review Job Po…
- `_normalize_label(text: str)` (line 1411) — Normalize a button label for comparison. - trim whitespace - lowercase - collapse repeated spaces - normalize & vs and - remove harmless punctuation
- `_is_negative_label(text: str)` (line 1429) — Check if label is a known negative (non-submit) action.
- `_candidate_score(node, *, dialog=None)` (line 1435) — Score a possible final-submission control. Only genuine final application submission controls receive a positive score. Navigation buttons such as Next, Continue, Review, or Review Job Post score zer…
- `find_submit_button(page)` (line 1569) — Return the actual final application submission control. Backward-compatible function name: callers can continue using find_submit_button(), but it now means FINAL submission only.
- `find_submit_button_with_evidence(page: Page)` (line 1668) — Find the final submission control and return evidence. Returns: (button_locator, evidence_dict) or (None, evidence_dict) Evidence dict contains: - candidate_count: number of valid candidates found -…
- `_submission_confirmed(page: Page)` (line 1834) — Verify that LinkedIn has actually confirmed the application. A submit click alone is never treated as success.
- `_collect_confirmation_evidence(page: Page)` (line 1878) — Collect structured confirmation evidence from the page. Returns a list of safe evidence identifiers (never raw text).
- `_confirmation_result_from_evidence(evidence: list[str])` (line 1961) — Determine confirmation result from collected evidence. Strong evidence -> CONFIRMED Weak/ambiguous -> NEEDS_REVIEW No evidence -> FAILED
- `_wait_for_submission_confirmation(page: Page, timeout_ms: int=10000)` (line 1985) — Poll for a real submission confirmation. Returns (confirmed, evidence_list).
- `submit_application(page: Page, auto_submit: bool=False)` (line 2018) — Submit the application only when explicitly enabled. auto_submit=False: Stop at review. auto_submit=True: Click the final Submit Application button and wait for deterministic confirmation before repo…
- `click_easy_apply(page: Page)` (line 2179) — Compatibility wrapper used by application.py. Returns True when the Easy Apply/application dialog was successfully opened. The workflow state may still be "unknown" immediately after opening because…
- `is_review_page(page: Page)` (line 2205) — Determine whether the current application dialog is at the final review/submission stage. Primary signal: A visible, enabled Submit Application control. Secondary signal: Strong review wording plus a…
- `is_easy_apply_dialog_open(page: Page)` (line 2267) — Return True if an Easy Apply/application dialog is currently visible.
- `debug_application_dialog(page: Page)` (line 2286) — Print useful diagnostics for the active application dialog. This is intentionally read-only.

## Imports (first-party)

- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[dryrun_job|dryrun_job.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

