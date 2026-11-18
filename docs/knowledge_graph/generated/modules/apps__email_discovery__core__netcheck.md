---
kind: source-module
source_path: apps/email_discovery/core/netcheck.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 09a1fd56f6d28edafe196e7def7a8776a1c876a2e77c10eadb7dcf7f0d2f674d
---

# apps/email_discovery/core/netcheck.py

> Network connectivity checks for email verification.

Generated structural note. Source file is authoritative: `apps/email_discovery/core/netcheck.py` (sha256 `09a1fd56f6d28eda…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/netcheck.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1190 bytes |
| Source sha256 | `09a1fd56f6d28edafe196e7def7a8776a1c876a2e77c10eadb7dcf7f0d2f674d` |

## Entry points

- `port25_open` (public_function, line 20) — via `lru_cache(maxsize=1)`
- `clear_port25_cache` (public_function, line 34)
- `check_host_port` (public_function, line 39)

## Classes

- None.

## Functions

- `port25_open(timeout: float=5.0)` (line 20) — Check if port 25 is open by testing connection to known mail servers. Cached per-process since this doesn't change during a run.
- `clear_port25_cache()` (line 34) — Clear the port 25 cache (for testing).
- `check_host_port(host: str, port: int=25, timeout: float=5.0)` (line 39) — Check if a specific host:port is reachable.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

