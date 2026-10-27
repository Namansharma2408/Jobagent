---
kind: source-module
source_path: apps/applications/exploration/indeed.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 9ffc54348dd9133b3ff69c6a697d522abca5dd36e307520901fda20362a5865a
---

# apps/applications/exploration/indeed.py

> Indeed application-surface exploration (read-only dry run). This module reuses the existing pieces rather than re-implementing them: * **discovery** — the Indeed board adapter (``IndeedBoard``) produces the job listings; nothing here scrapes Indeed a second time. * **listing observation** — ``apps.jobboards.boards.indeed_surface`` (``observe_surface``) reports the apply controls, the embedded for…

Generated structural note. Source file is authoritative: `apps/applications/exploration/indeed.py` (sha256 `9ffc54348dd9133b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/indeed.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 73050 bytes |
| Source sha256 | `9ffc54348dd9133b3ff69c6a697d522abca5dd36e307520901fda20362a5865a` |

## Entry points

- `is_unavailable_page` (public_function, line 185)
- `find_safe_apply_mode_control` (public_function, line 212)
- `provider_family` (public_function, line 257)
- `IndeedCandidate` (public_class, line 279) — via `dataclass`
- `FieldFinding` (public_class, line 305) — via `dataclass`
- `StepRecord` (public_class, line 376) — via `dataclass`
- `IndeedJobResult` (public_class, line 406) — via `dataclass`
- `IndeedExplorer` (public_class, line 487)
- `classify_field` (public_function, line 1722)
- `remediation_for` (public_function, line 1781)

## Classes

- `IndeedCandidate` (line 279) — One Indeed job listing to explore.
  - methods: `to_dict`
- `FieldFinding` (line 305) — One observed field, with its classification and fill outcome.
  - methods: `to_dict`
- `StepRecord` (line 376) — One explored application step.
  - methods: `to_dict`
- `IndeedJobResult` (line 406) — The outcome of exploring one job listing.
  - methods: `to_dict`
- `IndeedExplorer` (line 487) — Instrumented, read-only exploration of Indeed application flows. The explorer never submits. Every click goes through the :class:`~apps.applications.exploration.safety.NoSubmitGuard`, and the transpo…
  - methods: `__init__`, `_knowledge_store`, `_form_resolver`, `_form_engine`, `explore`, `_explore_inner`, `_navigate`, `_find_apply_control`, `_apply_locator`, `_open_application`, `_click_and_follow`, `_explore_steps`, `_acquire_form`, `_await_usable_session`, `_pick_apply_trigger`, `_wait_for_settle`, `_scan_page`, `_capture`, `_scan_frames`, `_classify_fields`, `_verify_fields`, `_read_back`, `_validation_signals`, `_score_readiness`, `_write_artifacts`

## Functions

- `is_unavailable_page(text: str)` (line 185) — Whether a rendered page says the posting is gone.
- `find_safe_apply_mode_control(page: Any, *, exclude_texts: set[str] | None=None)` (line 212) — Find a provider control that opens the application form. Only controls that are known to be safe in a dry run are returned: the control must match :data:`SAFE_APPLY_MODE_RE` and must not match :data:…
- `provider_family(url: str)` (line 257) — Classify the application-flow family of a URL. ``employer_hosted_unknown`` means: the application left Indeed and the employer runs a form this repository has no adapter for. That is a distinct flow…
- `classify_field(*, kind: str, mode: str, concept: str, fact_keys: list[str], has_answer: bool, confidence: float, resolution_source: str, required: bool, is_conditional: bool=False)` (line 1722) — Classify one observed field into exactly one category. Pure function, so the classification is unit-testable without a browser.
- `remediation_for(classification: str)` (line 1781) — The suggested remediation for a classification.
- `_values_match(live: str, expected: str, kind: str, options: list[dict[str, Any]])` (line 1828) — Whether the value read back from the control matches the answer.
- `_resolve_locator(page: Any, spec: Any)` (line 1861) — Resolve a LocatorSpec against a page, preferring a visible control.
- `_element_tag(locator: Any)` (line 1887) — The tag name of a locator (for diagnostics only).
- `_element_attr(locator: Any, name: str)` (line 1895) — One attribute of a locator (for diagnostics only).
- `_dialog_count(page: Any)` (line 1903) — How many dialogs are open on the page.
- `_ready_state(page: Any)` (line 1911) — The document ready state (for diagnostics only).
- `_safe_int(value: str)` (line 1919)
- `_host_of(url: str)` (line 1927)
- `_safe_url(page: Any)` (line 1936)
- `_body_text(page: Any, limit: int=20000)` (line 1943)
- `_page_ids(page: Any)` (line 1950)

## Imports (first-party)

- [[apps__applications__exploration__artifacts|apps/applications/exploration/artifacts.py]] — evidence: `static_import`
- [[apps__applications__exploration__failures|apps/applications/exploration/failures.py]] — evidence: `static_import`
- [[apps__applications__exploration__iframe_scan|apps/applications/exploration/iframe_scan.py]] — evidence: `static_import`
- [[apps__applications__exploration__recon|apps/applications/exploration/recon.py]] — evidence: `static_import`
- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `static_import`
- [[apps__applications__exploration__reveal|apps/applications/exploration/reveal.py]] — evidence: `static_import`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`
- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed_report|apps/applications/exploration/indeed_report.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

