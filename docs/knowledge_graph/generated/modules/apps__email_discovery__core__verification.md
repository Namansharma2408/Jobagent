---
kind: source-module
source_path: apps/email_discovery/core/verification.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: ef2c5facf377099151c6640bd7dba6be58682d33351bae1b42745929d13b6ef7
---

# apps/email_discovery/core/verification.py

> Email Verification Engine — orchestrates the multi-stage verification pipeline. Stages: 1. Syntax validation 2. DNS/MX checks (with multi-resolver agreement) 3. Gravatar existence check 4. Optional SMTP verification (via MCP or local) Ported from OpenLeads `openleads/emails/resolve.py` and OpenEnrich verification logic.

Generated structural note. Source file is authoritative: `apps/email_discovery/core/verification.py` (sha256 `ef2c5facf3770991…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/verification.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19139 bytes |
| Source sha256 | `ef2c5facf377099151c6640bd7dba6be58682d33351bae1b42745929d13b6ef7` |

## Entry points

- `VerificationSignals` (public_class, line 54) — via `dataclass`
- `VerificationEngine` (public_class, line 118)

## Classes

- `VerificationSignals` (line 54) — Aggregated signals for scoring.
  - methods: `__post_init__`, `to_dict`
- `VerificationEngine` (line 118) — Orchestrates the email verification pipeline.
  - methods: `__init__`, `verify_candidate`, `_collect_signals`, `_check_syntax`, `_lookup_mx`, `_classify_provider`, `_check_dns_health`, `_check_gravatar`, `_has_ground_truth`, `_check_learned_pattern`, `_verify_smtp`, `_verify_smtp_via_mcp`, `_verify_smtp_local`, `_probe_smtp_host`, `_learn_pattern_from_verified`, `_save_verification_result`

## Functions

- None.

## Imports (first-party)

- [[apps__email_discovery__config|apps/email_discovery/config.py]] — evidence: `static_import`
- [[apps__email_discovery__core__candidates|apps/email_discovery/core/candidates.py]] — evidence: `static_import`
- [[apps__email_discovery__core__domain_memory|apps/email_discovery/core/domain_memory.py]] — evidence: `static_import`
- [[apps__email_discovery__core__netcheck|apps/email_discovery/core/netcheck.py]] — evidence: `static_import`
- [[apps__email_discovery__core__patterns|apps/email_discovery/core/patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__core__scoring|apps/email_discovery/core/scoring.py]] — evidence: `static_import`
- [[apps__email_discovery__models|apps/email_discovery/models.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__api__views|apps/email_discovery/api/views.py]] — evidence: `static_import`
- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__management__commands__email_verify|apps/email_discovery/management/commands/email_verify.py]] — evidence: `static_import`
- [[apps__email_discovery__processing__batch|apps/email_discovery/processing/batch.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_verification|apps/email_discovery/tests/test_verification.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

