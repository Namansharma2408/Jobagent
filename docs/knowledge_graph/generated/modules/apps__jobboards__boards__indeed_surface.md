---
kind: source-module
source_path: apps/jobboards/boards/indeed_surface.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 73486a4d18b09c2ad3f1ff2ce1a1efb68e7ff7bd35358a2bf201924fcf54417d
---

# apps/jobboards/boards/indeed_surface.py

> Read-only observation of the Indeed *application surface*. This module describes **what an Indeed listing page exposes** without interacting with it: * the route the page landed on (requested -> observed), * the listing structure the page publishes as JSON-LD ``JobPosting``, * the apply control (native Indeed Apply vs. "Apply on company site"), * every applicant-facing form control the page rende…

Generated structural note. Source file is authoritative: `apps/jobboards/boards/indeed_surface.py` (sha256 `73486a4d18b09c2a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/indeed_surface.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 21693 bytes |
| Source sha256 | `73486a4d18b09c2ad3f1ff2ce1a1efb68e7ff7bd35358a2bf201924fcf54417d` |

## Entry points

- `ApplyControl` (public_class, line 109) — via `dataclass(frozen=True)`
- `FormControl` (public_class, line 129) — via `dataclass(frozen=True)`
- `IndeedSurfaceObservation` (public_class, line 160) — via `dataclass(frozen=True)`
- `observe_surface` (public_function, line 398)
- `sanitize_url` (public_function, line 461)
- `sanitize_observation` (public_function, line 483)
- `question_rows` (public_function, line 525)
- `provider_coverage` (public_function, line 589)

## Classes

- `ApplyControl` (line 109) — One observed apply control.
  - methods: `to_dict`
- `FormControl` (line 129) — One observed form control (structure only, never a value).
  - methods: `to_dict`, `label`
- `IndeedSurfaceObservation` (line 160) — The observed application surface of one Indeed listing.
  - methods: `apply_surface`, `apply_target_host`, `application_questions`

## Functions

- `_jsonld_posting(page: Any)` (line 232) — Return the DOM-embedded ``JobPosting`` object, when present.
- `_observe_apply_controls(page: Any)` (line 276)
- `_observe_form_controls(page: Any)` (line 337)
- `_observe_iframes(page: Any)` (line 377)
- `observe_surface(page: Any, *, job_id: str='', requested_url: str='')` (line 398) — Observe the currently rendered Indeed listing page (read-only). The page must already be on the listing. This function never clicks, types or submits.
- `sanitize_url(url: str)` (line 461) — Strip volatile/session parameters from a URL.
- `sanitize_observation(observation: IndeedSurfaceObservation)` (line 483) — Return a committable, sanitized description of one observation.
- `question_rows(observation: IndeedSurfaceObservation)` (line 525) — Map the observed applicant-facing controls to the ontology. Every row carries: * the compiled-ontology **concept** the question matches and that concept's **answer source** (``source_type`` / ``sourc…
- `provider_coverage(observations: list[IndeedSurfaceObservation])` (line 589) — Summarise what is known about Indeed's application surfaces. The record is explicit about what was observed and what was *not* observed (and why), so a gap is visible instead of silent.

## Imports (first-party)

- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[scripts__inspect_indeed_surface|scripts/inspect_indeed_surface.py]] — evidence: `static_import`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

