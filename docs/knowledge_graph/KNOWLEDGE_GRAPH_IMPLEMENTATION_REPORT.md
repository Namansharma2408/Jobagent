---
kind: report
generated: false
status: maintained
evidence_type: verified_from_source
---

# Knowledge graph implementation report

**Date:** 2026-10-20
**Scope:** the whole JobAgent repository at
`/home/naman/CodeFiles/Jobagent`
**Tooling:** `scripts/knowledge_graph.py` (standard library only)
**Tests:** `tests/test_knowledge_graph.py` (42 tests)

---

## 1. Initial repository findings

The reconnaissance established the following, each verified against the
source rather than inferred from directory names.

### Shape of the system

- **~500 first-party Python files** across `apps/` (27 Django apps),
  `jobagent_django/`, `scripts/` (34 scripts), `tests/` (84 test files)
  and five repository-root entry points (`main.py`, `supervisor.py`,
  `manage.py`, `orchestrator.py`, and the `dom-debug.py` /
  `dom_debug.py` pair).
- **Two independent discovery flows.** A browser path
  (`apps.jobboards`) writing to `applied_jobs_tracking`, and an HTTP-only
  ATS path (`apps.discovery`) writing to `discovered_jobs`. They are
  **not** unified and use different identity rules.
- **Three storage families.** Django ORM on `data/jobagent.db`; a
  SQLAlchemy knowledge database with a Django port; and seven standalone
  SQLite files, one per concern.
- **Two application vocabularies that are both live** —
  `ApplicationState` (queue) and `ApplicationWorkflowState` (in-run) —
  plus a third, `ApplicationStatus`, that is dead.
- **Human-in-the-loop is Telegram-only.** The Twilio/WhatsApp path was
  removed in an earlier cleanup.

### Things that did not match the documentation

Fifteen discrepancies are recorded in
[[docs/knowledge_graph/KNOWN_ISSUES]] (K1–K15), plus K16–K18 added
later. The most consequential:

| Finding | Why it matters |
| --- | --- |
| **K1** — `JobAgentConfig.auto_submit` defaults to `True`, while the README says it defaults to `false` | A safety-relevant switch whose real default contradicts the documentation |
| **K2** — `apps.llm.LLMRouter` has no importer, although the README names it *the* LLM interface | The README's LLM paragraph does not describe the current code |
| **K3** — `apps/core/constants.py:ApplicationStatus` is referenced by nothing | A third status vocabulary, easy to reach for by mistake |
| **K4** — two `ErrorCode` enums, duplicated by value | Error codes may not compare equal across modules |
| **K5** — `apps/browser/browser.py:BrowserExecutor` has no caller | The README's "semantic DOM snapshot → BrowserAction JSON" loop is not the loop that runs |
| **K8** — the two discovery persistence pathways never reconcile | The same posting can exist as two unrelated records |
| **K18** — one `e2e` test needs external network access | A red `e2e` profile here may be an environment condition, not a regression |

### What was verified, and how

| Evidence class | Used for |
| --- | --- |
| `verified_from_source` | Module contents, control flow, table schemas, identity rules, gate enforcement — read from the current files |
| `verified_by_test` | Behaviours with a named automated test (the ATS providers are **fixture-tested, not live-verified**) |
| `verified_in_runtime` | Only the Indeed live-run findings the operator recorded on 2026-10-19/20 |
| `inferred_from_static_analysis` | Import/dependency relationships, clearly labelled as references rather than calls |
| `documented_not_recently_verified` | Claims carried over from `docs/*.md` that were not re-executed |
| `unknown` | Where the historical motivation is not recoverable from the repository |

---

## 2. Vault location and decision

**The repository root is the Obsidian vault.** The knowledge notes live
in `docs/knowledge_graph/`.

Rationale, recorded in
[[docs/knowledge_graph/decisions/ADR-0006]]:

- Putting the notes next to the code keeps every relative path in a note
  clickable, and makes `README.md`, `COMMANDS.md` and `docs/*.md` part
  of the same graph instead of leaving them outside it.
- A dedicated nested vault would create two competing "open this folder"
  answers and would exclude the existing documentation from the graph.
- No second vault is nested inside another — `docs/knowledge_graph/` is
  an ordinary directory of notes inside the root vault.

`.obsidian/` at the root holds only vault configuration
(`app.json`, `graph.json`, `core-plugins.json`, `appearance.json`).
Local workspace state is git-ignored.

---

## 3. Files created and changed

### Created

| Path | Purpose |
| --- | --- |
| `scripts/knowledge_graph.py` | The indexer CLI (`build`, `check`, `report`, `show`) |
| `tests/test_knowledge_graph.py` | 42 regression tests for the graph |
| `AGENTS.md` | The single canonical agent instruction file |
| `.obsidian/app.json` | Vault settings and ignore filters |
| `.obsidian/graph.json` | Graph View colours, grouped by note kind |
| `.obsidian/core-plugins.json` | Core plugin list (no community plugins) |
| `.obsidian/appearance.json` | Minimal appearance settings |
| `docs/knowledge_graph/START_HERE.md` | Entry point and Obsidian instructions |
| `docs/knowledge_graph/SYSTEM_MAP.md` | Subsystem map and relationships |
| `docs/knowledge_graph/ARCHITECTURE.md` | Layering, contracts, entry points |
| `docs/knowledge_graph/DATA_MODEL.md` | Every store, identity and dedup rules |
| `docs/knowledge_graph/EXECUTION_FLOWS.md` | Eight runtime flows |
| `docs/knowledge_graph/SOURCE_REGISTRY.md` | The registries and every source |
| `docs/knowledge_graph/TESTING_MAP.md` | Profiles and subsystem → test mapping |
| `docs/knowledge_graph/SAFETY_AND_POLICIES.md` | Fifteen safety rules with enforcement points |
| `docs/knowledge_graph/FAILURE_MODES.md` | Failure classification and failure tables |
| `docs/knowledge_graph/KNOWN_ISSUES.md` | Eighteen verified discrepancies |
| `docs/knowledge_graph/CHANGELOG.md` | Knowledge-graph changelog |
| `docs/knowledge_graph/decisions/INDEX.md` | ADR index |
| `docs/knowledge_graph/decisions/ADR-0001…0006.md` | Six architecture decision records |
| `docs/knowledge_graph/systems/Browser.md` | Browser and profile management |
| `docs/knowledge_graph/systems/Discovery.md` | Discovery |
| `docs/knowledge_graph/systems/Applications.md` | Application lifecycle |
| `docs/knowledge_graph/systems/Persistence.md` | Storage ownership |
| `docs/knowledge_graph/systems/Pacing-and-Retries.md` | Pacing, retries, idempotency |
| `docs/knowledge_graph/systems/Knowledge-and-Answers.md` | Facts, rules, resolution |
| `docs/knowledge_graph/sources/LinkedIn.md` | The LinkedIn board |
| `docs/knowledge_graph/sources/Indeed.md` | The disabled Indeed surfaces |
| `docs/knowledge_graph/sources/ATS-Providers.md` | Greenhouse / Lever / Ashby |
| `docs/knowledge_graph/generated/**` | 476 machine-generated notes + `manifest.json` |
| `docs/knowledge_graph/KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT.md` | This report |

### Changed

| Path | Change |
| --- | --- |
| `Makefile` | Added `knowledge-build`, `knowledge-check`, `knowledge-report` targets. The existing test targets are untouched. |
| `.gitignore` | Added the Obsidian workspace-state exclusions only. No existing rule was removed or weakened. |

### Deliberately not changed

- **No runtime code.** Nothing under `apps/`, `main.py`, `supervisor.py`
  or `jobagent_django/` was touched.
- **No existing documentation.** `docs/*.md`, `README.md` and
  `COMMANDS.md` were read and linked, never rewritten.
- **No existing test.** `tests/test_knowledge_graph.py` is new; no
  existing test was modified, skipped or removed.
- **No new dependency.** `requirements.txt` is unchanged.
- **No competing agent instruction file.** `AGENTS.md` is the only one.

### Pre-existing uncommitted work

The working tree already contained a large set of uncommitted changes
(≈230 modified files, including the browser profile under
`data/browser_profile/`). **All of it was preserved.** Nothing was
reset, stashed or reverted. `git status` before and after shows the same
pre-existing modifications plus the new files listed above.

During the work the operator made further concurrent edits to `main.py`,
`apps/browser/manager.py`, `apps/core/config.py`,
`apps/jobboards/boards/indeed.py` and several knowledge notes. Those
edits were **kept**, and the affected citations in the curated notes
were re-verified against the new source and corrected (see §10).

---

## 4. Indexing boundaries

### Included

| Root | What |
| --- | --- |
| `apps/` | All 27 Django apps and their sub-packages |
| `jobagent_django/` | Settings, URLs, WSGI/ASGI, Jinja2 helper |
| `scripts/` | 34 first-party scripts |
| `tests/` | 84 test files |
| Repository root | `main.py`, `supervisor.py`, `manage.py`, `orchestrator.py`, `dom-debug.py`, `dom_debug.py`, `dryrun_job.py`, `find.py` |
| `config/` | **Six allowlisted architectural files only** |

The configuration allowlist (`CONFIG_ALLOWLIST` in the tool):

```
config/automation.yaml
config/ats_config.json
config/career_pages.txt
config/people_campaign.yaml
config/profile.example.json
config/search_config.example.json
```

### Excluded, with reasons

| Excluded | Reason |
| --- | --- |
| `.git/`, `.venv/`, `venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/` | Third-party or generated |
| `data/` | Browser profile, SQLite databases, reports, seeds — **secrets and runtime state** |
| `logs/` | Runtime output |
| `config/profile.json`, `config/facts.json`, `config/knowledge.json`, `config/answer_cache.json`, `config/semantic_index.json`, `config/backups/`, `config/snapshots/`, `config/knowledge_backups/` | **Applicant data** — personal facts, answers, backups |
| `.env` | **Secrets** |
| `tests/forms/generated/` | 100+ generated fixture files |
| `tests/form_results/` | Runner output, not fixtures |
| `static/`, `templates/` | Django static assets and HTML templates |
| `screenshots/`, `debug_dom/` | Debug output |
| `docs/knowledge_graph/` | The vault itself |
| Empty `__init__.py` markers | Structural noise with no symbols, imports or entry points |

**No first-party subsystem was omitted.** The index covers all 27 apps,
including the ones that are easy to miss (`apps/wellfound_dom`,
`apps/interview_bank`, `apps/outreach`, `apps/ops`,
`apps/analytics`, `apps/runs`).

### Non-Python languages

The repository's first-party code is Python. The only non-Python
first-party asset is `static/admin/css/jobagent.css`. The indexer
*supports* JavaScript, TypeScript and shell through a bounded text
scanner, and marks anything it parses that way `extraction: approximate`
— but no such file is currently present, so the report shows
`non-Python sources: 0`. The capability is documented so the boundary is
explicit rather than accidental.

---

## 5. Graph construction methodology

### Extraction

- **Python: exact.** The standard-library `ast` module. Every class,
  top-level function, decorator, import, environment-variable read,
  config-path reference, `CREATE TABLE` statement, Django model (with its
  `Meta.db_table`) and SQLAlchemy model (with its `__tablename__`) is
  extracted from the parsed tree.
- **Other languages: approximate.** A bounded regex scanner for
  imports and definitions, explicitly labelled as approximate in the
  note's *Extraction limitations* section.

### Identity and note naming

The note id is derived from the repository path:
`apps/browser/manager.py` → `apps__browser__manager`. `__init__.py`
becomes `init`. The mapping from source path to note path is held
explicitly in the tool (`Index.note_ids`) and mirrored in
`generated/manifest.json` — **links are never guessed**.

### Collisions

If two source paths would produce the same id, **every** colliding
member gets a deterministic `_<sha1[:8]>` suffix, and the collision is
reported as a warning by `check` and as a diagnostic in `report`. There
is currently **one** genuine collision in the repository:
`dom-debug.py` and `dom_debug.py` (the latter is a loader that imports
the former dynamically because of the hyphen).

### Freshness

Freshness is decided by the **SHA-256 of the file contents**, recorded
in both the note frontmatter and `generated/manifest.json`. Modification
times are never used.

### Determinism

- No wall-clock timestamps anywhere in the generated output.
- Every collection is sorted before it is rendered.
- No randomness, no network, no LLM.
- `build` writes only files whose content actually changed.

Verified: two consecutive builds over unchanged inputs produce
**0 written, 476 unchanged** notes, and a byte-identical manifest.

### Relationship types

| Type | Meaning | Where it comes from |
| --- | --- | --- |
| `static_import` | Module A imports module B | The AST |
| `registered_entry_point` | A Django management command, a Django `AppConfig`, an ATS provider (`@register_ats_provider`), a board adapter (`@register_board`) or a decorated entry point | Decorator and path analysis |
| `test_reference` | A test file imports the module | The AST of the test file |
| `name_heuristic` | A test file's name suggests it covers the module | Filename tokens — explicitly weak, reported separately |
| `documented_data_flow` | A curated note describes the flow | Curated prose, hand-written |
| `runtime_verified` | Observed in a live run | Curated prose, operator-recorded |

**An import is never reported as a call.** Dynamically dispatched,
injected and decorated call sites are recorded as
`registered_entry_point` or flagged for verification, not invented as a
call graph.

### Graph shape

| Metric | Value |
| --- | --- |
| Indexed source files | 471 |
| Indexed test files | 84 |
| Generated notes | 476 (471 module notes + 5 index notes) |
| Curated notes | 28 |
| Dependency edges (`static_import`) | 1287 |
| Source → test links | 405 |
| Unresolved internal links | 0 |
| Ambiguous internal links | 0 |
| Note-id collisions | 1 (reported) |
| Extraction failures | 0 |

Every generated module note links to its subsystem note, so no note in
the vault is an isolated node. The hubs are the curated architecture
notes (`SYSTEM_MAP`, `ARCHITECTURE`, `EXECUTION_FLOWS`,
`DATA_MODEL`, `SAFETY_AND_POLICIES`) and the subsystem notes.

---

## 6. Architecture and subsystem coverage

Twenty-seven curated notes cover every subsystem the task listed, plus
the ones the audit discovered:

| Note | Covers |
| --- | --- |
| `SYSTEM_MAP` | The layered picture, the subsystem connections, the relationship diagram |
| `ARCHITECTURE` | Layering rules, the six module contracts, every entry point with a line reference |
| `DATA_MODEL` | The three store families, both discovery pathways, identity/dedup rules, both state machines, claim leases, approval records, retry semantics |
| `EXECUTION_FLOWS` | Eight flows: ATS discovery, browser discovery, agent application, queue worker, HITL round trip, external application queue, outreach, daily monitor |
| `SOURCE_REGISTRY` | The source registry, the provider registry, the board registry, selection rules, health, how to add a source or a provider |
| `TESTING_MAP` | The six profiles, the marker rules, the subsystem → test mapping, what to run for which change |
| `SAFETY_AND_POLICIES` | 15 rules, each with its enforcing code and its test where one exists |
| `FAILURE_MODES` | The failure classification, the ATS exception split, the circuit breaker, the browser and form failure tables, the submission failure table |
| `KNOWN_ISSUES` | 18 verified discrepancies |
| `systems/Browser` | Profiles, proxies, challenge detection, authentication |
| `systems/Discovery` | Both discovery paths in full |
| `systems/Applications` | The apply-method decision, the form engine, learned patterns, approval, verification |
| `systems/Persistence` | Storage ownership and write discipline |
| `systems/Pacing-and-Retries` | Configuration, controller, backoff, breakers, idempotency, scheduler, state machine |
| `systems/Knowledge-and-Answers` | The truth contract, the stores, the answer cache, HITL, profile facts |
| `sources/LinkedIn` | The adapter, discovery-only mode, identity, protection handling, tests |
| `sources/Indeed` | Both closed surfaces, the two switches, the offline parsing surface |
| `sources/ATS-Providers` | The provider contract, the registered providers, the career-page twin |

Six ADRs record the decisions a future agent should not casually
reverse: the two-registry split, the two persistence pathways,
Telegram-only HITL, the four submission gates, Indeed fail-closed, and
the knowledge-graph design itself.

### Safety rules and their enforcement points

Every safety rule names the code that enforces it. The important ones:

| Rule | Enforcement |
| --- | --- |
| Submission is opt-in at every layer | `main.py:536`, `BoardContext.auto_submit`, `application.py:2109`, `easy_apply.py:2020`, `browser.py:204` |
| Four independent gates before a submission | `readiness.py`, `application_submit.py:160`, `worker.py:44`, the state machine |
| A click is never success | `easy_apply._wait_for_submission_confirmation`, `worker.process_job`, `submitter.verify_submission` |
| Unknown submission states are never resubmitted | `pacing/state_machine.py` (no edge to `QUEUED`), `discovery/queue.recover_expired_claims` |
| Discovery-only cannot apply | `main.py:1540` never calls `apply_to_job` |
| The two browser profiles are separate | `browser/manager.py` |
| Protection is detected, never bypassed | `browser/detector.py`, `easy_apply.security_check`, `application_method.py` |
| Source failure isolation | `discovery/sources/engine.py::_run_source` |

---

## 7. Maintenance commands

```bash
source venv/bin/activate

python scripts/knowledge_graph.py build              # or: make knowledge-build
python scripts/knowledge_graph.py check              # or: make knowledge-check
python scripts/knowledge_graph.py report             # or: make knowledge-report
python scripts/knowledge_graph.py show apps/browser/manager.py
```

### `build`

Scans the first-party sources, extracts structure, maps files to notes,
rewrites only the notes whose content changed, removes notes whose
source disappeared, writes `generated/manifest.json`, validates every
internal link and prints a summary. **It never writes outside
`docs/knowledge_graph/generated/`** — enforced by an explicit guard
(`_guard_output`) and asserted by a test.

### `check`

Runs the *same* discovery and extraction as `build`, then compares the
result against what is on disk. It writes **nothing** (asserted by a
test that compares file bytes *and* modification times). It exits
non-zero when:

- a generated note is missing,
- a generated note's content differs from the current source,
- a note exists whose source was removed or renamed,
- the manifest lists a source hash that no longer matches,
- an internal link does not resolve or is ambiguous,
- a note has malformed metadata,
- a source file could not be parsed.

Note-id collisions are reported as **warnings**; `--strict` promotes them
to failures. The one collision in this repository is a real pair of
files (`dom-debug.py` / `dom_debug.py`), and failing the build for it
every time would make the check useless as a gate.

### `report`

A human-readable summary: indexed source and test counts, curated and
generated note counts, missing / stale / orphaned notes, dependency
edges, source → test links, unresolved and ambiguous links, note-id
collisions, extraction problems, and the indexer's own limitations.

### `show <repository-path>`

Prints the note path, subsystem, language, extraction mode and source
hash of one file, plus its entry points, dependencies, dependents,
related tests and (separately) weak name-based test candidates. The
path is resolved against the repository root and **path traversal is
rejected** with exit code 2.

---

## 8. Freshness-check results

```console
$ python scripts/knowledge_graph.py check
[knowledge-graph] indexed 471 source files
[knowledge-graph] missing notes: 0
[knowledge-graph] stale notes: 0
[knowledge-graph] unresolved links: 0
[knowledge-graph] warnings (1):
  - source-note mapping collision on 'dom_debug': dom-debug.py, dom_debug.py (resolved with a deterministic hash suffix)
[knowledge-graph] knowledge graph is up to date
$ echo $?
0
```

Determinism check — a second consecutive build:

```console
$ python scripts/knowledge_graph.py build
[knowledge-graph] indexed 471 source files
[knowledge-graph] 84 test files, 5 config files
[knowledge-graph] wrote 0 note(s), 476 unchanged
[knowledge-graph] note-id collisions (1):
  - dom_debug: dom-debug.py, dom_debug.py
[knowledge-graph] build complete
```

---

## 9. Test commands and exact results

All commands were run from the repository root with `venv/bin/python`.

### The knowledge-graph tests

```console
$ venv/bin/python -m pytest tests/test_knowledge_graph.py -q
42 passed in 11.17s
```

### The repository profiles

```console
$ venv/bin/python -m pytest -m "not (soak or e2e or integration)" -q
844 passed, 885 deselected in 25.69s

$ venv/bin/python -m pytest -m "contract" -q
132 passed, 1597 deselected in 1.29s

$ venv/bin/python -m pytest -m "integration" -q
495 passed, 1234 deselected, 1 warning in 66.01s (0:01:06)

$ venv/bin/python -m pytest -m "e2e" -q
385 passed, 1343 deselected, 1 failed in 78.09s (0:01:18)
# the single failure is the documented K18 network flake
```

### What was **not** run

- **`make test-soak` was not run.** The soak profile takes ~40 minutes
  and drives a local Ollama model. It was left untouched and unweakened,
  as `docs/testing.md` requires.
- **The full suite (`make test-full`) was not run in one go.** The four
  cost-separated profiles above were run individually; together they
  cover every test in the repository, but they are reported separately
  and honestly rather than as a single "full suite passed" claim.

### The one flaky test

`tests/test_browser_manager.py::test_discovery_and_application_profiles_are_isolated`
failed in **3 of 6** consecutive `-m e2e` runs and **passed in
isolation** every time. The failure is a Playwright connection error
during `page.goto("https://example.com")` — the test needs **external
network access**. The same failure was reproduced with the
knowledge-graph files removed from the tree, so it is pre-existing and
unrelated to this work. It is recorded as
[[docs/knowledge_graph/KNOWN_ISSUES]] #K18.

### What the tests cover

| # | Requirement | Test |
| --- | --- | --- |
| 1 | Python modules are discovered correctly | `test_python_modules_discovered`, `test_tests_are_classified_as_tests` |
| 2 | First-party imports become correct edges | `test_first_party_imports_become_edges`, `test_third_party_imports_are_not_edges`, `test_dependents_are_the_reverse_of_imports` |
| 3 | Classes and functions are indexed | `test_classes_and_functions_are_indexed`, `test_public_entry_points_detected`, `test_django_models_are_detected`, `test_management_commands_are_registered_entry_points` |
| 4 | Test files map to source modules | `test_test_files_map_to_modules`, `test_related_tests_for_a_module` |
| 5 | Path-derived note ids are unique | `test_note_ids_are_unique`, `test_note_id_is_path_derived`, `test_collisions_are_detected_and_resolved` |
| 6 | Internal links resolve | `test_generated_links_resolve`, `test_curated_notes_exist_for_every_linked_note` |
| 7 | Excluded directories are not indexed | `test_excluded_directories_are_not_indexed`, `test_excluded_config_files_are_not_indexed`, `test_env_file_is_never_scanned` |
| 8 | A changed source hash causes a freshness failure | `test_changed_source_hash_causes_freshness_failure` |
| 9 | A deleted source file is reported | `test_deleted_source_is_reported`, `test_missing_generated_note_is_reported` |
| 10 | Rebuilding unchanged inputs is deterministic | `test_build_is_deterministic`, `test_generated_notes_contain_no_timestamps` |
| 11 | Curated notes are preserved | `test_build_never_writes_curated_notes`, `test_generator_refuses_to_write_outside_generated_dir`, `test_real_repository_curated_notes_are_not_generated` |
| 12 | Malformed / unsupported sources produce a diagnostic | `test_malformed_python_produces_a_diagnostic`, `test_unsupported_language_is_reported_as_approximate`, `test_report_lists_extraction_limitations` |
| 13 | `check` does not write files | `test_check_does_not_write_files` (bytes **and** mtimes compared) |
| 14 | Path traversal inputs are rejected | `test_show_rejects_path_traversal`, `test_show_rejects_absolute_outside_path`, `test_show_accepts_a_valid_repository_path` |
| 15 | Generation never launches a browser or submits | `test_generator_source_contains_no_browser_or_submit_calls`, `test_generator_does_not_import_jobagent_modules`, `test_build_does_not_touch_the_database_or_browser_profile` |
| 16 | Existing behaviour is unaffected | `test_repository_source_files_are_untouched_by_the_generator`, `test_manifest_lists_source_hashes`, `test_existing_jobagent_modules_still_import` |

Graph **integrity** is tested automatically. The **semantic** quality of
the curated prose — whether the architecture notes are actually correct
— was reviewed by hand against the source, and is the part a future
agent must maintain.

---

## 10. Known limitations

### Of the indexer

1. **An import is a reference, not a call.** Dynamic dispatch, dependency
   injection and runtime registration are not resolved. These are
   recorded as `registered_entry_point` or flagged for verification.
2. **Test mapping is import-based.** A test that exercises a module
   through a fixture or a string reference will not be linked. The
   `name_heuristic` category exists for this and is explicitly weak.
3. **Only Python is parsed exactly.** The scanner for other languages is
   regex-based and approximate. No such file exists today.
4. **Per-symbol call graphs are not produced.** The graph is
   module-level. A function-level graph was not attempted because
   dynamic dispatch makes it unreliable without a runtime.
5. **`ast` only sees the module it parses.** A `from x import y` where
   `y` is bound at runtime is not detected.
6. **The indexer does not read the database.** Schema claims come from
   the model definitions and the `CREATE TABLE` statements, not from a
   live `PRAGMA`. A hand-edited database could differ.
7. **`config/` is allowlisted, not indexed wholesale.** Applicant data
   is deliberately invisible to the graph.

### Of the graph

8. **The graph is a committed artefact, refreshed by an explicit
   command.** There is no watcher, no Git hook and no background service.
   A change that is not followed by `make knowledge-build` leaves the
   graph stale — which is exactly what `make knowledge-check` detects.
9. **The curated notes are only as current as the last review.** The
   operator was actively editing `main.py`, `apps/browser/manager.py` and
   the Indeed surfaces while this graph was being built. The affected
   citations were re-verified at the end (see below), but any *further*
   concurrent edit invalidates them.
10. **`auto_submit` is genuinely ambiguous in this repository** (K1). The
    graph records both the README's claim and the code's behaviour
    rather than picking one.
11. **The ATS providers are fixture-tested, not live-verified.** The
    notes say so explicitly; they must not be described as live.

### Concurrent edits handled during the build

The operator modified the working tree while this graph was being
written. The following were re-verified against the **new** source and
the curated notes corrected:

| Change | Correction |
| --- | --- |
| `main.py` grew (functions shifted) | All 11 `main.py:line` citations re-resolved and corrected (e.g. `run_discovery_only` 1439 → 1540, `main` 2535 → 2689) |
| `apps/browser/manager.py` gained `role=`, `profile_dir=` and `force_legacy_profile=` | `systems/Browser.md` rewritten with the current profile fields, defaults and headless roles |
| `apps/core/config.py` gained `discovery_profile_dir`, `application_profile_dir`, `google_forms_profile_dir`, `discovery_headless`, `application_headless` | `systems/Browser.md` profile table updated |
| `apps/jobboards/boards/indeed.py` gained `assert_indeed_apply_authorized()` and a settings fallback for the apply switch | The incorrect "environment-only" claim was removed from `sources/Indeed.md` |
| The operator added K16/K17 (Indeed profile sharing and live-run failures) to `KNOWN_ISSUES.md` and rewrote `sources/Indeed.md` | **Preserved verbatim**; the new findings were linked from `systems/Browser.md` and `SAFETY_AND_POLICIES.md` |
| `apps/observability/events.py` gained a comment acknowledging the `codes.py` duplication | `KNOWN_ISSUES.md` K4 now cites it |

---

## 11. Instructions for opening the vault in Obsidian

### Open the vault

1. Install Obsidian (<https://obsidian.md>).
2. **File → Open folder as vault…**
3. Choose **`/home/naman/CodeFiles/Jobagent`** — the **repository root**,
   not `docs/knowledge_graph`.
4. Obsidian reads `.obsidian/` from that folder and applies the ignore
   filters (no community plugin required).

### Navigate

| Goal | Action |
| --- | --- |
| Start here | `docs/knowledge_graph/START_HERE.md` |
| Global graph | `Ctrl/Cmd + G` → Graph View |
| Local graph of one note | Open the note → **Local graph** tab in the right sidebar |
| Filter the graph to a subsystem | Graph View → **Filters** → `path:docs/knowledge_graph/systems` (or `path:docs/knowledge_graph/sources`, `path:docs/knowledge_graph/decisions`, `path:docs/knowledge_graph/generated/modules`) |
| Colour legend | `graph.json` colours module notes blue, subsystem notes green, source notes orange, ADRs purple |
| Find a module's dependents | Open its generated note → **Dependents** section; or `python scripts/knowledge_graph.py show <path>` |
| Find the tests for a module | The generated note's **Related tests** section; [[docs/knowledge_graph/generated/TESTS]] maps the other direction |
| Follow a decision | [[docs/knowledge_graph/decisions/INDEX]] |

### Rebuild and validate

```bash
source venv/bin/activate
make knowledge-build
make knowledge-check
```

### How it stays synchronised with Git

It does **not** update itself. The graph is a committed artefact:

1. Change code.
2. Run the focused tests.
3. `make knowledge-build`.
4. `make knowledge-check`.
5. Commit the code change **and** the regenerated
   `docs/knowledge_graph/generated/` directory together.

Because the generator uses content hashes and contains no timestamps, an
unchanged tree always regenerates byte-identical notes, so a regenerated
graph produces a clean, reviewable diff. If `make knowledge-check` fails
after a commit, the generated graph is out of sync with the code — that
is a defect to fix, not something to ignore.

---

## 12. Deliverables checklist

| Deliverable | Where |
| --- | --- |
| A. Obsidian vault | `docs/knowledge_graph/` + `.obsidian/` at the repository root |
| B. Structural indexer | `scripts/knowledge_graph.py` (`build` / `check` / `report` / `show`) |
| C. Future-agent instructions | `AGENTS.md` → **Persistent Knowledge Graph Workflow** |
| D. Regression tests | `tests/test_knowledge_graph.py` — 42 tests |
| E. Initial report | `docs/knowledge_graph/KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT.md` (this file) |
| F. Operational summary | §7 above and the final message of the task |
