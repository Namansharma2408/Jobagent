---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# START HERE — JobAgent knowledge graph

This is the entry point for **every** coding agent that touches this
repository. It is a navigation layer over the real source code, not a
replacement for it. The source code in `apps/`, `main.py`, `supervisor.py`
and `tests/` remains authoritative; where this vault and the code
disagree, the code wins and this vault is stale (and `check` will say so).

## What this is

- **Curated notes** (this directory, minus `generated/`) describe system
  behaviour, concepts, decisions, operational rules and known
  limitations. They are hand-maintained and are **never** rewritten by
  the generator.
- **Generated notes** (`generated/`) describe mechanically extracted
  structure: file paths, symbols, imports, dependency edges, test links
  and source hashes. They are rewritten wholesale by
  `python scripts/knowledge_graph.py build`.

## Read in this order

1. [[docs/knowledge_graph/SYSTEM_MAP]] — the subsystems and how they connect.
2. [[docs/knowledge_graph/ARCHITECTURE]] — layering, entry points, module contracts.
3. The subsystem note for the area you are changing:
   [[docs/knowledge_graph/systems/Browser]] · [[docs/knowledge_graph/systems/Discovery]] · [[docs/knowledge_graph/systems/Applications]] ·
   [[docs/knowledge_graph/systems/Persistence]] · [[docs/knowledge_graph/systems/Pacing-and-Retries]] ·
   [[docs/knowledge_graph/systems/Knowledge-and-Answers]] ·
   [[docs/knowledge_graph/systems/Lead-Discovery]]
4. [[docs/knowledge_graph/EXECUTION_FLOWS]] — the actual runtime sequences.
5. [[docs/knowledge_graph/DATA_MODEL]] — tables, models, identity and dedup rules.
6. [[docs/knowledge_graph/SOURCE_REGISTRY]] — which sources exist and what each one really does.
   Per source: [[docs/knowledge_graph/sources/LinkedIn]] ·
   [[docs/knowledge_graph/sources/Indeed]] ·
   [[docs/knowledge_graph/sources/ATS-Providers]].
7. [[docs/knowledge_graph/SAFETY_AND_POLICIES]] — the rules that protect the operator.
8. [[docs/knowledge_graph/FAILURE_MODES]] and [[docs/knowledge_graph/KNOWN_ISSUES]] — what breaks and why.
9. [[docs/knowledge_graph/TESTING_MAP]] — which tests to run.
10. [[docs/knowledge_graph/decisions/INDEX]] — decisions that should not be casually reversed.
11. [[docs/knowledge_graph/generated/INDEX]] — the machine-generated module graph.
12. [[docs/knowledge_graph/KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT]] — how this
    graph was built, what it covers, and what it does not.
13. [[docs/knowledge_graph/CHANGELOG]] — what changed in the graph itself.

## Vault location

**Open `/home/naman/CodeFiles/Jobagent` (the repository root) as the
Obsidian vault.** The vault root is the repository root, so the knowledge
notes in `docs/knowledge_graph/` sit next to the source they describe and
every relative path in a note is clickable.

`.obsidian/` holds only vault configuration. Workspace state
(`workspace.json`, `workspace-mobile.json`) is git-ignored so a developer's
open tabs never enter the repository history.

## Opening and navigating in Obsidian

| Goal | How |
| --- | --- |
| Global graph | `Ctrl/Cmd+G` — Graph View shows every note that links to another |
| Local graph of one note | Open the note, then the *Local graph* tab in the right sidebar |
| Filter the graph to a subsystem | In Graph View, use the **Filters** search box, e.g. `path:docs/knowledge_graph/systems`. Or use the **local graph** of a subsystem note and enable *Existing and new links* → *Show more* |
| Find every module of one subsystem | [[docs/knowledge_graph/generated/MODULES]] is grouped by subsystem |
| Find which modules depend on a file | The generated note for that file lists **Dependents**; `python scripts/knowledge_graph.py show <path>` prints the same data in the terminal |
| Find the tests for a file | The generated note lists **Related tests**; [[docs/knowledge_graph/generated/TESTS]] maps tests to the modules they import |
| Follow a decision | [[docs/knowledge_graph/decisions/INDEX]] |

## Rebuilding and validating the index

```bash
source venv/bin/activate

python scripts/knowledge_graph.py build     # regenerate the structural graph
python scripts/knowledge_graph.py check     # freshness + link validation (no writes)
python scripts/knowledge_graph.py report    # human-readable summary
python scripts/knowledge_graph.py show apps/browser/manager.py
```

`make knowledge-build` and `make knowledge-check` wrap the same commands.

`check` exits non-zero when the graph is stale, when a source file was
added/removed/renamed without a rebuild, when an internal link does not
resolve, or when two source files would map to the same note id.

## How the graph stays synchronised with Git

It does **not** update itself. There is no watcher, no hook and no
background service. The graph is a committed artefact that is refreshed by
an explicit, deterministic command:

1. An agent changes code.
2. The agent runs the focused tests.
3. The agent runs `python scripts/knowledge_graph.py build`.
4. The agent runs `python scripts/knowledge_graph.py check` and
   `python scripts/knowledge_graph.py report`.
5. The agent commits the regenerated `docs/knowledge_graph/generated/`
   directory together with the code change.

Because the generator uses content hashes (not modification times) and
contains no timestamps, an unchanged tree always regenerates byte-identical
notes. If `check` fails after a commit, the generated graph is out of sync
with the code — that is a defect to fix, not something to ignore.

## Evidence vocabulary

Curated notes mark every important claim with one of:

| Marker | Meaning |
| --- | --- |
| `verified_from_source` | Read directly from the current source code |
| `verified_by_test` | A named automated test asserts it |
| `verified_in_runtime` | Observed in a live browser/run |
| `inferred_from_static_analysis` | Reasoned from the code, not executed |
| `documented_not_recently_verified` | Claimed by existing docs, not re-checked |
| `unknown` | Not established |

The generated notes use the evidence categories `static_import`,
`registered_entry_point`, `test_reference` and `name_heuristic`. A link
edge is a **reference**, never proof of an executed call.

## Boundaries of this graph

- Only first-party code under `apps/`, `jobagent_django/`, `scripts/`,
  `tests/` and the repository-root entry points is indexed.
- Third-party code, browser profiles, logs, `data/`, the SQLite databases,
  `venv/` and generated fixture corpora are excluded.
- Applicant data under `config/` (profile, facts, answers, snapshots,
  backups) is **not** indexed; only architectural config files are.
- Non-Python languages are parsed with a bounded scanner and are marked
  `approximate`.
