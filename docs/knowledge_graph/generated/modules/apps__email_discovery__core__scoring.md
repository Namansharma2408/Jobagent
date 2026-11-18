---
kind: source-module
source_path: apps/email_discovery/core/scoring.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 5b5be66d6b9d7a3af4ce2a2a7d59f7b7f4bc86316fd1623048f10e714b369a9f
---

# apps/email_discovery/core/scoring.py

> Consensus scoring — turn a bag of independent signals into one honest decision. The job of the whole engine is to answer a single question: **is it safe to send to this address?** Returns a tier that drives the send decision: * ``safe`` — multiple independent signals agree it's real → send by default. * ``risky`` — plausible but unconfirmed (catch-all, port-25-blocked guess) → keep, don't send un…

Generated structural note. Source file is authoritative: `apps/email_discovery/core/scoring.py` (sha256 `5b5be66d6b9d7a3a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/scoring.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9825 bytes |
| Source sha256 | `5b5be66d6b9d7a3af4ce2a2a7d59f7b7f4bc86316fd1623048f10e714b369a9f` |

## Entry points

- `assess` (public_function, line 30)
- `score_signals` (public_function, line 192)

## Classes

- None.

## Functions

- `assess(s: dict)` (line 30) — Fold all signals into ``{score, tier, confidence, reasons, confidence_pct}``. ``tier`` drives the send decision; ``confidence`` keeps vocabulary; ``reasons`` is a short human explanation; ``confidenc…
- `_verdict(score: int, tier: str, confidence: str, reasons: list, role: bool=False, pct: int | None=None)` (line 171)
- `score_signals(s: dict)` (line 192) — Map signals to ``{"confidence", "score"}`` (0-100). Kept stable for v2 callers.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_scoring|apps/email_discovery/tests/test_scoring.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

