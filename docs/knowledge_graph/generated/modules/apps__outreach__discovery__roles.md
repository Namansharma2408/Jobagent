---
kind: source-module
source_path: apps/outreach/discovery/roles.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: d7933194286356d8e6f6a62b8cce6f8cbf6c23f9db773eda066343e479ef8158
---

# apps/outreach/discovery/roles.py

> Role classification for hiring decision-maker discovery. The taxonomy is deliberately **rule based** and **configurable**: every category, phrase and weight lives in data (``DEFAULT_RULES``) and can be overridden from the configuration file (``config/discovery.yaml``). Three positive categories, following the discovery brief: ``recruiter_hr`` (Priority A) Recruiters and HR professionals: technica…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/roles.py` (sha256 `d7933194286356d8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/roles.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 22473 bytes |
| Source sha256 | `d7933194286356d8e6f6a62b8cce6f8cbf6c23f9db773eda066343e479ef8158` |

## Entry points

- `RoleRule` (public_class, line 138) — via `dataclass(frozen=True)`
- `normalize_title` (public_function, line 458)
- `phrase_match` (public_function, line 468)
- `looks_like_a_title` (public_function, line 476)
- `is_recruitment_firm` (public_function, line 488)
- `RoleClassification` (public_class, line 508) — via `dataclass`
- `classify_role` (public_function, line 541)
- `rules_from_config` (public_function, line 673)
- `with_rules` (public_function, line 717)

## Classes

- `RoleRule` (line 138) — One classification rule. ``phrases`` the title phrases that trigger the rule (normalized comparison); ``category`` the positive category the rule assigns; ``family`` the scoring family - one family c…
  - methods: `matches`
- `RoleClassification` (line 508) — The outcome of the role classifier.
  - methods: `is_qualified`, `category_label`, `to_dict`

## Functions

- `_rule(label: str, category: str, family: str, phrases: tuple[str, ...], *, requires_context: str='', confidence: float=0.95)` (line 167)
- `normalize_title(text: str | None)` (line 458) — Normalize a title for phrase matching (case/accents/punctuation).
- `phrase_match(text: str, phrase: str)` (line 468) — True when ``phrase`` occurs in ``text`` on word boundaries.
- `looks_like_a_title(text: str | None)` (line 476) — Reject link labels and phrases that are not job titles.
- `is_recruitment_firm(company_name: str | None)` (line 488) — Whether the employer name shows a recruitment / staffing business.
- `_context_satisfied(rule: RoleRule, context: dict | None)` (line 493)
- `classify_role(title: str | None, *, headline: str='', company_name: str='', context: dict | None=None, rules: tuple[RoleRule, ...] | None=None)` (line 541) — Classify a profile into a discovery role category. The classification is deterministic: the same title and context always produce the same result, and every decision is explained.
- `rules_from_config(payload: dict | None)` (line 673) — Build the rule set from the configuration file. The configuration format is a list of rule mappings:: rules: - label: technical_recruiter category: recruiter_hr family: recruiter phrases: ["technical…
- `with_rules(rules: tuple[RoleRule, ...], **changes)` (line 717) — Return a copy of a rule with the given changes (helper for tests).

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__config|apps/outreach/discovery/config.py]] — evidence: `static_import`
- [[apps__outreach__discovery__scoring|apps/outreach/discovery/scoring.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `static_import`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `test_reference`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

