---
kind: source-module
source_path: apps/email_discovery/core/candidates.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: 50a64c848ae6e7b71b555fe8fe9e304babaa7b41694b8a6c679945b048eceb32
---

# apps/email_discovery/core/candidates.py

> Name → domain → candidate email permutations, plus the shared local-part grammar. Pure helpers (no network) so they unit-test cleanly. ``PATTERN_TEMPLATES`` is the single source of truth for the local-part shapes we understand; both candidate generation (here) and pattern learning (:mod:`apps.email_discovery.core.patterns`) use it, so a learned pattern always round-trips to a candidate we can bui…

Generated structural note. Source file is authoritative: `apps/email_discovery/core/candidates.py` (sha256 `50a64c848ae6e7b7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/core/candidates.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7012 bytes |
| Source sha256 | `50a64c848ae6e7b71b555fe8fe9e304babaa7b41694b8a6c679945b048eceb32` |

## Entry points

- `ascii_fold` (public_function, line 75)
- `name_parts` (public_function, line 82)
- `fill` (public_function, line 93)
- `candidate_emails` (public_function, line 107)
- `is_role_account` (public_function, line 123)
- `is_disposable` (public_function, line 129)
- `is_free_provider` (public_function, line 134)
- `is_common_pattern` (public_function, line 139)
- `domain_of` (public_function, line 151)
- `is_probable_domain` (public_function, line 162)
- `local_tokens` (public_function, line 172)
- `normalize_email` (public_function, line 182)

## Classes

- None.

## Functions

- `ascii_fold(text: str)` (line 75) — 'Jakubův' → 'jakubuv', 'Müller' → 'muller', 'Łukasz' → 'lukasz' (lowercase).
- `name_parts(full_name: str)` (line 82) — Split a display name into ASCII-folded (first, last) local-part tokens.
- `fill(template: str, first: str, last: str)` (line 93) — Render a local-part template for a name. None if it needs a part we lack.
- `candidate_emails(full_name: str, domain: str)` (line 107) — Generate likely addresses for ``full_name`` at ``domain``, most-likely first.
- `is_role_account(email: str)` (line 123) — True if the local-part is a generic/role mailbox (info@, sales@, ...).
- `is_disposable(domain: str)` (line 129) — True if the domain is a known disposable/throwaway mail provider.
- `is_free_provider(domain: str)` (line 134) — True if the domain is a free/personal mailbox provider (gmail.com, …).
- `is_common_pattern(email: str, full_name: str)` (line 139) — True if ``email`` uses one of the two most prevalent patterns (first / first.last).
- `domain_of(website: str)` (line 151) — Reduce a URL/host to a bare lowercase domain. ``https://www.Acme.com/x`` → ``acme.com``.
- `is_probable_domain(token: str)` (line 162) — True if ``token`` looks like a real registrable domain (acme.com), not a code/file token (react.js) or a sentence fragment.
- `local_tokens(local_part: str)` (line 172) — Split a structured local-part into its alphabetic name tokens. ``"ada.lovelace"`` → ``["ada", "lovelace"]``; the single source of truth for turning a harvested address back into name tokens (used by…
- `normalize_email(email: str)` (line 182) — Normalize an email address to lowercase.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__email_discovery__core__init|apps/email_discovery/core/__init__.py]] — evidence: `static_import`
- [[apps__email_discovery__core__patterns|apps/email_discovery/core/patterns.py]] — evidence: `static_import`
- [[apps__email_discovery__core__verification|apps/email_discovery/core/verification.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__company_resolver|apps/email_discovery/discovery/company_resolver.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__pattern_inference|apps/email_discovery/discovery/pattern_inference.py]] — evidence: `static_import`
- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__email_discovery__tests__test_candidates|apps/email_discovery/tests/test_candidates.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

