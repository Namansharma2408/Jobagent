# JobAgent — Testing Architecture and Profiles

This document defines the cost-separated test profiles. A green `fast` profile is
**never** proof that all tests pass; run `full` (or the relevant profile) before
a release.

## Latest browser-profile verification (2026-11-19)

- `venv/bin/python -m pytest -q`: **2,607 passed, 1 warning**, 2,203.16 s.
- `venv/bin/python -m pytest -q tests/browser tests/test_browser_manager.py tests/test_indeed_browser_discovery.py`: **69 passed**.
- `venv/bin/python manage.py check`: **no issues**.
- `venv/bin/python scripts/knowledge_graph.py check`: **fresh**, no stale/missing notes or unresolved links; one existing `dom_debug` source-note collision warning.
- Changed Python scope passed Ruff with `E402` ignored for existing Django/bootstrap and script path setup. Repository-wide `python -m ruff check .` still reports **129 findings**, mostly existing repository issues; the whole-repository lint profile is not green.

## Measured baseline (2026-10-17)

- Complete suite: **1575 tests passed, 1 warning, exit 0**, in **2168.19 s (36:08)**.
- Measured via `venv/bin/python -m pytest -q --durations=0` (log:
  `/tmp/opencode/durations_baseline.log`). Total of 4478 individual durations
  were below 0.005 s and hidden by pytest.
- The three soak tests dominate: `test_soak.py::TestSoak::test_form_engine_100_cycles`
  (800.59 s), `test_runtime_drift` (800.06 s), `test_100_form_cycles` (401.11 s)
  ≈ 2001 s (≈ 92 % of total). They drive a local LLM (ollama) and repeated
  form cycles, which is why they are isolated in the `soak` profile.
- Two opencode-provider tests take 34.95 s and 32.88 s (timeout behaviour).
- The remaining ≈ 1560 tests complete in roughly 12 s.

## Measured baseline (2026-10-21, web-discovery source replaces the paid provider)

- `venv/bin/python -m pytest -m "not (soak or e2e or integration)" -q`:
  **1192 passed**, 1032 deselected, ~29 s.
- `venv/bin/python -m pytest -m "contract" -q`: **233 passed**, ~2 s.
- `venv/bin/python -m pytest -m "integration" -q`: **630 passed**, ~78 s.
- `venv/bin/python -m pytest -m "e2e" -q`: **396 passed, 2 failed**, ~79 s.
  The two failures are **pre-existing and unrelated** to the lead-discovery
  subsystem: two assertions in `tests/test_application_worker.py` expect the
  note `"already"` while the operator's uncommitted change in
  `apps/applications/worker.py` now returns `"already verified"`.
  Browser profile policy tests use fake Playwright contexts and do not require
  a live browser or external network access.
- The complete suite (`make test-full`, ~36 min) was **not** re-measured for
  this change; the 2026-10-17 baseline above still describes it.

The lead-discovery test files are:

| File | Marker | Focus |
|---|---|---|
| `tests/test_leadgen_personas.py` | fast | Tier A/B/C classification, the "manager" trap, historical titles |
| `tests/test_leadgen_companies.py` | fast | Size boundaries (49/50/5000/5001), conflicts, industry fit |
| `tests/test_leadgen_geo.py` | fast | Global country matrix, ambiguity, aliases |
| `tests/test_leadgen_queries.py` | fast | Narrow queries, dialects, native filters, matrix bounds |
| `tests/test_leadgen_validation.py` | fast | Profile URL, employment recency, hiring evidence, verdicts |
| `tests/test_leadgen_sources.py` | contract | Manual import, source restrictions, rate limits, retries |
| `tests/test_leadgen_cli.py` | integration | Every management command, dry-run, filters |
| `tests/test_leadgen_dedup.py` | integration | Duplicate hierarchy, identical names, fuzzy matching |
| `tests/test_leadgen_discovery.py` | integration | Ledger, resume, restrictions, repeated runs |
| `tests/test_leadgen_exports.py` | integration | CSV/XLSX, unicode, formula injection, 0 and 10 000 contacts |
| `tests/test_leadgen_outreach.py` | integration | Drafts, placeholders, workflow, opt-out enforcement |
| `tests/test_leadgen_pipeline.py` | integration | Import, provenance, review queue, suppression |
| `tests/test_leadgen_web_discovery.py` | contract | Web discovery: robots enforcement, permitted HTML parsing, malformed/duplicate URLs, 403/404/429/5xx, budgets, resume, idempotency, size boundaries, exports |
| `tests/test_leadgen_public_sources.py` | contract | The independent public sources: registration, capability checks, the observed refusal facts, the directory parsers, the item-page size evidence |
| `tests/test_leadgen_metrics.py` | integration | The discovery metrics, the source yield report, the eligibility audit |
| `tests/test_leadgen_operator_store.py` | contract | The operator's own store: reading, normalization, manual-only restriction |
| `tests/test_leadgen_acquisition.py` | integration | Pipeline stages, budgets, target stop, resume, idempotency, company enrichment |

## Profiles

| Profile | Command | Marker filter | Typical cost | When to use |
|---|---|---|---|---|
| fast | `make test-fast` | `not (soak or e2e or integration)` | ~12 s | Normal edits: unit + focused regressions + contract |
| contract | `make test-contract` | `contract` | seconds | Provider interfaces, fake HTTP, normalization, adapters |
| integration | `make test-integration` | `integration` | tens of seconds | Discovery engine, DB, persistence, failure isolation |
| e2e | `make test-e2e` | `e2e` | ~1–2 min | Local Django/Playwright + heavy external-service tests |
| soak | `make test-soak` | `soak` | ~40 min | Repeated cycles, concurrency, recovery (keep `-s` for output) |
| full | `make test-full` | (none) | ~36 min | CI / pre-release validation |

Exact pytest equivalents:

```bash
# fast
venv/bin/python -m pytest -m "not (soak or e2e or integration)" -q
# contract
venv/bin/python -m pytest -m "contract" -q
# integration
venv/bin/python -m pytest -m "integration" -q
# e2e
venv/bin/python -m pytest -m "e2e" -q
# soak (keep -s to see cycle output)
venv/bin/python -m pytest -m "soak" -q -s
# full
venv/bin/python -m pytest -q
```

Lint (changed scope and baseline):

```bash
venv/bin/python -m ruff check .
# Baseline after this cleanup: 124 findings remain, mostly E402/E702/E701 style and unused locals; touched files are clean.
```

## Marker classification

Markers are registered in `pytest.ini` and assigned centrally in
`tests/conftest.py::pytest_collection_modifyitems` (by test file name). The rules
are intentionally conservative: when in doubt a test is left unmarked so it still
runs in `fast` rather than being silently skipped.

- `soak` — `tests/test_soak.py`, `tests/test_recovery_verification.py`
- `e2e` — browser/Playwright and heavy external-service tests
  (`test_browser_manager.py`, `test_application_*.py`, `test_upload_validation.py`,
  `test_failure_injection.py`, `test_form_engine_fixes.py`,
  `test_people_connect_*.py`, `test_wellfound_live_*.py`, `test_people_cli.py`)
- `integration` — DB/engine/persistence/cross-provider tests
  (`test_discovery_*.py`, `test_ats_worker.py`, `test_health_transitions.py`,
  `test_pacing*.py`, `test_state_machine.py`, `test_database_graph.py`,
  `test_graph_migration.py`, `test_integration_flow.py`,
  `test_jobagent_throughput.py`, `test_scanner_bulk.py`,
  `test_needs_review_harvest.py`, `test_form_readiness.py`,
  `test_django_models.py`, `test_observability.py`,
  `test_opencode_provider.py`, `test_openrouter_provider.py`,
  `test_local_model_hybrid.py`, `test_external_applications.py`,
  `test_job_queue.py`, `test_question_ontology_compiler.py`)
- `contract` — provider interfaces, fake HTTP, normalization, adapters
  (`test_ats_*.py`, `test_ats_registry.py`, `test_board_adapters.py`,
  `test_boards_registry.py`, `test_source_registry.py`,
  `test_indeed_integration.py`)
- unmarked (fast) — unit tests and focused regressions.

Deselected tests are reported by pytest (e.g. `1575 passed, X deselected`),
so no profile silently hides coverage.

## Safety and coverage guarantees

- The slow soak coverage is **retained**, not removed or weakened: it runs via
  `make test-soak` and `make test-full`.
- No iteration counts were reduced to make tests fast; the speedup comes from
  selecting a subset, not from changing test logic.
- `make test-full` still executes every test, including soak and e2e.
- Pre-release validation: run `make test-full` plus `make lint`. There is no CI
  workflow in this repository, so this is the manual release gate.
- A green `fast` profile must never be reported as "all tests pass".
- Do not add new testing frameworks or overlapping scripts; extend the marker
  sets and this document instead.
