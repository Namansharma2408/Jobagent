---
kind: changelog
generated: false
status: maintained
---

# Knowledge graph changelog

Changes to the **knowledge graph itself** (not to JobAgent's behaviour).
For JobAgent's own history, use `git log`.

The format follows Keep a Changelog: `Added`, `Changed`, `Fixed`,
`Deprecated`, `Removed`.

---

## [Unreleased]

Nothing yet.

---

## [2026-10-20] — Initial knowledge graph

### Added

- **The vault.** `docs/knowledge_graph/` inside the repository-root
  Obsidian vault, with `.obsidian/` vault configuration at the root.
  Curated notes live in `docs/knowledge_graph/`; generated notes live in
  `docs/knowledge_graph/generated/`.
- **Curated notes**
  - [[docs/knowledge_graph/START_HERE]] — the entry point, the Obsidian instructions, the
    maintenance commands and the evidence vocabulary.
  - [[docs/knowledge_graph/SYSTEM_MAP]] — the subsystems, their connections and a Mermaid
    flowchart of the layered architecture.
  - [[docs/knowledge_graph/ARCHITECTURE]] — layering, module contracts, entry points,
    cross-cutting contracts.
  - [[docs/knowledge_graph/DATA_MODEL]] — every store, both discovery persistence pathways,
    identity and dedup rules, queue transitions, approval records.
  - [[docs/knowledge_graph/EXECUTION_FLOWS]] — eight runtime flows, each step linked to the
    module that implements it.
  - [[docs/knowledge_graph/SOURCE_REGISTRY]] — the two registries plus the board registry.
  - [[docs/knowledge_graph/TESTING_MAP]] — the profiles, the marker rules and the
    subsystem → test mapping.
  - [[docs/knowledge_graph/SAFETY_AND_POLICIES]] — fifteen safety rules, each with its
    enforcing code.
  - [[docs/knowledge_graph/FAILURE_MODES]] — the failure classification and the
    per-subsystem failure tables.
  - [[docs/knowledge_graph/KNOWN_ISSUES]] — fifteen verified discrepancies between the
    documentation, the README and the current code.
  - [[docs/knowledge_graph/systems/Browser]], [[docs/knowledge_graph/systems/Discovery]], [[docs/knowledge_graph/systems/Applications]],
    [[docs/knowledge_graph/systems/Persistence]], [[docs/knowledge_graph/systems/Pacing-and-Retries]],
    [[docs/knowledge_graph/systems/Knowledge-and-Answers]].
  - [[docs/knowledge_graph/sources/LinkedIn]], [[docs/knowledge_graph/sources/Indeed]], [[docs/knowledge_graph/sources/ATS-Providers]].
  - [[docs/knowledge_graph/decisions/INDEX]] and six ADRs (ADR-0001 … ADR-0006).
  - [[docs/knowledge_graph/KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT]] — the
    initial report: findings, vault decision, indexing boundaries,
    methodology, coverage, relationship types, commands, freshness
    results, exact test results, limitations and Obsidian instructions.
- **The indexer** — `scripts/knowledge_graph.py` with four commands:
  `build`, `check`, `report` and `show <path>`. Standard library only;
  `ast` for Python, a bounded scanner for other languages; content-hash
  freshness; no timestamps; no network; no LLM; never writes outside
  `docs/knowledge_graph/generated/`.
- **The regression suite** — `tests/test_knowledge_graph.py`, in the
  `fast` profile.
- **Makefile targets** — `knowledge-build` and `knowledge-check`.
- **`AGENTS.md`** — the canonical agent instruction file, with the
  `Persistent Knowledge Graph Workflow` section.

### Notes

- The indexer excludes `venv/`, `data/`, `logs/`, browser profiles, the
  generated fixture corpora and everything under `config/` except the
  six architectural configuration files. Applicant data (`profile.json`,
  `facts.json`, `knowledge.json`) is never indexed.
- The generator writes only to `docs/knowledge_graph/generated/`;
  curated notes cannot be overwritten by a rebuild. This is enforced by
  a guard in the tool and asserted by a test.

Versions are dated entries; there is no external release feed.
