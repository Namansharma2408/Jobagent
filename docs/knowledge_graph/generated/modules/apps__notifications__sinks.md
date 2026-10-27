---
kind: source-module
source_path: apps/notifications/sinks.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: d684fcad0a8cadf3bf99012a2347c8476a35a9e878d9381b180fc01bb5c08061
---

# apps/notifications/sinks.py

> Optional notification sinks (Phase 26). Sinks are fire-and-forget observers: discovery, persistence, queueing, and the application worker NEVER depend on them. The database/state machine remains authoritative; a failing sink must never break the pipeline (:func:`notify_safely` swallows every sink error). - :class:`LogNotificationSink` — default; structured log lines only. - :class:`TelegramNotifi…

Generated structural note. Source file is authoritative: `apps/notifications/sinks.py` (sha256 `d684fcad0a8cadf3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/sinks.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2456 bytes |
| Source sha256 | `d684fcad0a8cadf3bf99012a2347c8476a35a9e878d9381b180fc01bb5c08061` |

## Entry points

- `NotificationEvent` (public_class, line 26) — via `dataclass(frozen=True)`
- `NotificationSink` (public_class, line 36)
- `LogNotificationSink` (public_class, line 40)
- `TelegramNotificationSink` (public_class, line 56)
- `notify_safely` (public_function, line 71)

## Classes

- `NotificationEvent` (line 26)
- `NotificationSink` (line 36) — inherits Protocol
  - methods: `send`
- `LogNotificationSink` (line 40) — Default sink: log lines, no external dependencies.
  - methods: `__init__`, `send`
- `TelegramNotificationSink` (line 56) — Optional Telegram delivery reusing the existing Telegram client.
  - methods: `__init__`, `send`

## Functions

- `notify_safely(sink: NotificationSink | None, event: NotificationEvent)` (line 71) — Deliver ``event``; sink failures never propagate to the pipeline.

## Imports (first-party)

- [[apps__notifications__telegram_client|apps/notifications/telegram_client.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

