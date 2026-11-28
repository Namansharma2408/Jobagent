---
kind: index
generated: false
status: maintained
---

# Architecture decision records

Small, numbered records for decisions that a future coding agent should
**not casually reverse**.

Each ADR records the context, the decision, the reasoning, the
alternatives that were considered, the consequences, the affected
modules and the available evidence.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| `accepted` | In force now |
| `proposed` | Decided but not yet implemented |
| `superseded` | Replaced by a later ADR |
| `rejected` | Considered and declined |

## Historical honesty

JobAgent's git history predates most of these records. Where the
original motivation is not recoverable from the code, the ADR says so
explicitly and records the **current** rationale instead. Nothing here
is invented history.

## Index

| ADR | Title | Status |
| --- | --- | --- |
| [[docs/knowledge_graph/decisions/ADR-0001]] | Separate the source registry from the provider registry | accepted |
| [[docs/knowledge_graph/decisions/ADR-0002]] | Keep two discovery persistence pathways | accepted |
| [[docs/knowledge_graph/decisions/ADR-0003]] | Telegram is the only human-in-the-loop transport | accepted |
| [[docs/knowledge_graph/decisions/ADR-0004]] | Submission requires four independent gates | accepted |
| [[docs/knowledge_graph/decisions/ADR-0005]] | Indeed stays fail-closed by default | accepted |
| [[docs/knowledge_graph/decisions/ADR-0006]] | The knowledge graph is a repository-root Obsidian vault, regenerated explicitly | accepted |
| [[docs/knowledge_graph/decisions/ADR-0007]] | A refused source is paused, not retried; the operator's browser may be driven | accepted |
| [[docs/knowledge_graph/decisions/ADR-0008]] | Form answers come from facts via intents; an LLM may only point at a fact | accepted |
| [[docs/knowledge_graph/decisions/ADR-0009]] | Per-job resume tailoring only reorders the applicant's own LaTeX | accepted |
| [[docs/knowledge_graph/decisions/ADR-0010]] | Per-job approval is optional; submission is automatic after the gates | accepted |

## How to write a new ADR

1. Take the next free number.
2. Copy the structure of an existing ADR.
3. Put it in `docs/knowledge_graph/decisions/`.
4. Add a row to the table above.
5. Link it from the affected subsystem note.

Do not rewrite an accepted ADR to change a decision — write a new one
and mark the old one `superseded`.
