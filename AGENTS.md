# AGENTS.md

Instructions for coding agents working in this repository.

This file is the **single canonical agent instruction file** for
JobAgent. Do not create competing instruction files (`OPENCODE.md`,
`CLAUDE.md`, `.cursorrules`, …) with contradictory requirements. If a
rule needs to change, change it here.

---

## What this project is

JobAgent is a multi-board job discovery and application agent built on
Playwright, Django and local LLMs. It finds jobs, fills application
forms, asks a human when it cannot answer a question, and submits only
under explicit approval.

Key entry points:

| Entry point | What it does |
| --- | --- |
| `main.py` | Primary runner: boards, career pages, `--discover-only`, outreach, auth, Wellfound DOM |
| `supervisor.py` | 5-hour continuous loop that shells out to `main.py` |
| `manage.py` | Django entry point; every `apps/*/management/commands/` command |
| `scripts/` | One-off tooling, dataset builders, live Wellfound runners |

The full command reference is `COMMANDS.md`. The architecture is
`README.md`. Neither is a substitute for reading the source.

---

## Persistent Knowledge Graph Workflow

JobAgent ships an Obsidian-compatible knowledge graph that maps the
architecture, dependencies, execution flows, interfaces, source
integrations, tests, safety requirements, known failures and operational
procedures of the whole system.

**Vault root:** the repository root. **Knowledge notes:**
`docs/knowledge_graph/`. Start at
[`docs/knowledge_graph/START_HERE.md`](docs/knowledge_graph/START_HERE.md).

The graph is a **navigation and architectural-memory layer**. The source
code, configuration, database schemas and tests remain authoritative. When
the graph and the code disagree, the code is right and the graph is
stale.

### Before starting a task

1. Read [`docs/knowledge_graph/START_HERE.md`](docs/knowledge_graph/START_HERE.md)
   (or `docs/knowledge_graph/SYSTEM_MAP.md` if you only need the shape
   of the system).
2. Read `SYSTEM_MAP.md` and the relevant subsystem notes in
   `docs/knowledge_graph/systems/` (`Browser`, `Discovery`,
   `Applications`, `Persistence`, `Pacing-and-Retries`,
   `Knowledge-and-Answers`).
3. Search the generated module graph for the affected files and their
   dependents:
   - `docs/knowledge_graph/generated/MODULES.md` — every indexed source
     file, grouped by subsystem.
   - `docs/knowledge_graph/generated/DEPENDENCIES.md` — the raw import
     edges.
   - `docs/knowledge_graph/generated/modules/<path-derived-id>.md` — the
     note for one file, with its entry points, imports, dependents and
     related tests.
   - Terminal shortcut: `python scripts/knowledge_graph.py show <path>`.
4. Read the relevant tests (`docs/knowledge_graph/TESTING_MAP.md`), the
   known issues (`docs/knowledge_graph/KNOWN_ISSUES.md`) and the ADRs
   (`docs/knowledge_graph/decisions/INDEX.md`) that constrain the area.
5. Run the knowledge-graph freshness check:

   ```bash
   source venv/bin/activate
   python scripts/knowledge_graph.py check
   ```

6. If the check reports stale notes, regenerate the graph **before**
   relying on it:

   ```bash
   python scripts/knowledge_graph.py build
   ```

7. Inspect the actual source code for the target functionality and for
   every safety-critical assumption it makes. The graph tells you
   *where to look*; it never replaces reading the code.

You do not need to read every source file. A targeted architectural trail
is usually enough — but reading additional files is not forbidden when
the change demands it.

### During a task

1. Follow the documented data flow and the module contracts in
   `docs/knowledge_graph/ARCHITECTURE.md` and
   `docs/knowledge_graph/EXECUTION_FLOWS.md`.
2. Verify every assumption against the current source code. The graph
   records the evidence category of each claim; if a claim is
   `inferred_from_static_analysis` or `documented_not_recently_verified`,
   confirm it before relying on it.
3. Never turn an inference into a confirmed runtime fact in the notes.
4. Respect the safety policies in
   `docs/knowledge_graph/SAFETY_AND_POLICIES.md`. If a change would
   weaken a gate, stop and raise it instead.
5. Update the architecture notes when a verified behaviour, module
   responsibility or interface changes. Keep the update in the note that
   owns the topic.
6. Record new unresolved issues and design decisions where they are
   useful (`KNOWN_ISSUES.md`, a new ADR in `decisions/`).
7. Do not rewrite unrelated curated notes. Do not edit generated notes
   by hand — they are overwritten by `build`.

### After changing code

1. Run the focused tests for the area you touched.
2. Run the appropriate wider regression profile
   (`docs/testing.md`, `make test-fast` / `make test-integration` /
   `make test-e2e`).
3. Rebuild the structural graph:

   ```bash
   python scripts/knowledge_graph.py build
   ```

4. Validate freshness and links:

   ```bash
   python scripts/knowledge_graph.py check
   python scripts/knowledge_graph.py report
   ```

5. Update curated knowledge **only where necessary** — a changed
   contract, a new failure mode, a resolved issue.
6. Record verification evidence: which command you ran, what the result
   was, and whether the change was verified by a test or only by reading
   the code.
7. Report any unresolved stale notes, unsupported relationships or
   unresolved links. Do not hide them.

**A code change is not finished until the graph has been rebuilt and
checked.** A small change still changes the graph: a new import, a new
file or a renamed module is exactly what the freshness check exists to
catch.

---

## Safety rules that are not optional

These are summarised from
[`docs/knowledge_graph/SAFETY_AND_POLICIES.md`](docs/knowledge_graph/SAFETY_AND_POLICIES.md).
Read that note before touching anything in `apps/browser/`,
`apps/applications/`, `apps/authagent/` or `apps/jobboards/`.

- **Never bypass a security control.** No CAPTCHA solving, no
  protection evasion, no auth-wall workarounds. Detection only; the
  operator resolves the challenge manually.
- **Final submission is gated.** A real submission needs a passing
  readiness gate, a per-job approval in `data/review_approvals.jsonl`,
  `JOBAGENT_ALLOW_SUBMIT=1`, and a verified confirmation. `--dry-run`
  always wins over `--auto-submit`.
- **A click is never proof of a submission.** Without an observable
  confirmation the job becomes `UNKNOWN_SUBMISSION_STATE` and is never
  auto-resubmitted.
- **Approval is per job id.** There is no "approve all" and no global
  submit flag.
- **Discovery-only never applies.** `--discover-only` must not call
  `apply_to_job` and must not take a queue claim.
- **Keep the two browser profiles separate.** The discovery profile and
  the application profile are physically distinct. Never point discovery
  at the operator's authenticated session.
- **Never commit credentials.** The browser profile lives in
  `data/browser_profile/` and is git-ignored. The LinkedIn password does
  not belong in `config/profile.json`.
- **Never scan or log applicant secrets.** `config/profile.json`,
  `config/facts.json`, `config/knowledge.json` and `.env` are personal
  data; the knowledge-graph tooling deliberately does not index them.

---

## Repository conventions

- **Python only, standard library first.** Do not add a dependency for
  convenience. The knowledge-graph indexer is stdlib-only on purpose.
- **Configuration is centralised.** Pacing, retry and provider settings
  live in `config/automation.yaml`; runtime settings live in the Django
  `JobAgentConfig` model. Do not hardcode values that have a config
  home.
- **Follow the existing test profile structure.** Markers live in
  `pytest.ini` and are assigned in `tests/conftest.py`. Do not add a new
  testing framework or an overlapping script; extend the marker sets.
- **Do not weaken the slow coverage.** The soak profile is slow on
  purpose. Speed comes from selecting a subset, not from removing
  assertions.
- **Use `venv/bin/python`** (or activate the venv) rather than assuming
  a system interpreter.
- **Report test results honestly.** Give the exact command and the exact
  result. Never report the full suite as passing unless
  `make test-full` actually ran.

---

## Commands

```bash
source venv/bin/activate

# Tests
make test-fast          # unit + focused regressions (~12 s)
make test-contract      # provider interfaces, adapters
make test-integration   # discovery, DB, persistence, failure isolation
make test-e2e           # browser / heavy workflows
make test-soak          # slow repeated-cycle coverage (keep, do not drop)
make test-full          # everything
make lint               # ruff check .

# Knowledge graph
python scripts/knowledge_graph.py build
python scripts/knowledge_graph.py check
python scripts/knowledge_graph.py report
python scripts/knowledge_graph.py show apps/browser/manager.py
make knowledge-build
make knowledge-check
```

---

## Key documentation

| Document | Use it for |
| --- | --- |
| `COMMANDS.md` | Every CLI invocation, with flags and safety invariants |
| `README.md` | The architecture overview (note: some of it has drifted — see `KNOWN_ISSUES.md`) |
| `docs/testing.md` | Test profiles, markers, cost, and the measured baseline |
| `docs/source_registry.md` | The source registry and discovery engine (partially drifted) |
| `docs/ats_discovery.md` | ATS endpoints, pagination, limitations |
| `docs/linkedin_jobs_integration.md` | LinkedIn discovery-only design |
| `docs/indeed_integration.md` | Why Indeed is closed and what would be needed to open it |
| `docs/browser_profile.md` | The persistent browser profile |
| `docs/job_lifecycle.md` | The application lifecycle |
| `docs/JOBAGENT_PRODUCT_AND_EXECUTION_GUIDE.md` | Product-level view of the system |
| `docs/knowledge_graph/` | The persistent knowledge graph (start at `START_HERE.md`) |

When a document and the code disagree, the code wins — and the
discrepancy belongs in `docs/knowledge_graph/KNOWN_ISSUES.md`.
