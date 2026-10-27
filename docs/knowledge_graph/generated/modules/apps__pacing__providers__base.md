---
kind: source-module
source_path: apps/pacing/providers/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: f0f393ebd306b46cd7ceff36626fe362e52730184081e9adf5caa1b4fc1743a9
---

# apps/pacing/providers/base.py

> Provider adapter interface + concrete adapters. Each adapter owns its selectors, readiness conditions, pacing configuration, retry policy, error classification, and submission verification. Adapters never contain arbitrary sleeps — waiting goes through readiness conditions or the PacingController.

Generated structural note. Source file is authoritative: `apps/pacing/providers/base.py` (sha256 `f0f393ebd306b46c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/providers/base.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3005 bytes |
| Source sha256 | `f0f393ebd306b46cd7ceff36626fe362e52730184081e9adf5caa1b4fc1743a9` |

## Entry points

- `ApplicationPreparationResult` (public_class, line 16) — via `dataclass`
- `ApplicationFillResult` (public_class, line 23) — via `dataclass`
- `ApplicationSubmissionResult` (public_class, line 31) — via `dataclass`
- `ApplicationVerificationResult` (public_class, line 39) — via `dataclass`
- `JobApplicationProvider` (public_class, line 45)
- `BaseATSAdapter` (public_class, line 59)
- `GreenhouseAdapter` (public_class, line 82)
- `LeverAdapter` (public_class, line 87)
- `WorkdayAdapter` (public_class, line 92)
- `adapter_for_url` (public_function, line 97)

## Classes

- `ApplicationPreparationResult` (line 16)
- `ApplicationFillResult` (line 23)
- `ApplicationSubmissionResult` (line 31)
- `ApplicationVerificationResult` (line 39)
- `JobApplicationProvider` (line 45) — inherits Protocol
  - methods: `canHandle`, `prepareApplication`, `fillApplication`, `submitApplication`, `verifySubmission`
- `BaseATSAdapter` (line 59)
  - methods: `canHandle`, `prepareApplication`, `fillApplication`, `submitApplication`, `verifySubmission`
- `GreenhouseAdapter` (line 82) — inherits BaseATSAdapter
- `LeverAdapter` (line 87) — inherits BaseATSAdapter
- `WorkdayAdapter` (line 92) — inherits BaseATSAdapter

## Functions

- `adapter_for_url(url: str)` (line 97)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

