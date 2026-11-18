---
kind: source-module
source_path: apps/authagent/auth_universal.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: authagent
language: python
extraction: exact
sha256: 2dffb92a82304ced8e163eb4ab4dbd7fe346f10ed4578179af5a421936897f4d
---

# apps/authagent/auth_universal.py

> Universal authentication engine. Logs in or signs up on ANY website using credentials from the .env file, behaving as human-like as possible: EMAIL -> default login email (required) PASSWORD -> default password (required) <SITE>_EMAIL / <SITE>_PASSWORD -> optional per-site override, e.g. LINKEDIN_EMAIL=... INDEED_PASSWORD=... Capabilities ------------ - Detects email/username/password fields on a…

Generated structural note. Source file is authoritative: `apps/authagent/auth_universal.py` (sha256 `2dffb92a82304ced…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/authagent/auth_universal.py` |
| Subsystem | `authagent` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 47219 bytes |
| Source sha256 | `2dffb92a82304ced8e163eb4ab4dbd7fe346f10ed4578179af5a421936897f4d` |

## Entry points

- `MissingCredentials` (public_class, line 58)
- `AuthChallengeRequired` (public_class, line 62)
- `AuthStatus` (public_class, line 66)
- `AuthResult` (public_class, line 78) — via `dataclass`
- `site_token` (public_function, line 96)
- `resolve_credentials` (public_function, line 103)
- `classify_intent` (public_function, line 284)
- `find_error_term` (public_function, line 312)
- `detect_challenge_terms` (public_function, line 321)
- `left_login_path` (public_function, line 327)
- `UniversalAuth` (public_class, line 415)
- `universal_login_fallback` (public_function, line 1248)
- `start_persistent_context` (public_function, line 1265)

## Classes

- `MissingCredentials` (line 58) — inherits RuntimeError — No usable credentials found in the environment.
- `AuthChallengeRequired` (line 62) — inherits RuntimeError — Challenge/CAPTCHA appeared while running headless.
- `AuthStatus` (line 66) — inherits str, Enum
- `AuthResult` (line 78)
  - methods: `ok`
- `UniversalAuth` (line 415) — Log in / sign up on any site inside an existing Playwright context.
  - methods: `__init__`, `login`, `signup`, `_page`, `_visible_text`, `_frames`, `_first_visible`, `_find_password_anywhere`, `_find_login_form_anywhere`, `_has_authenticated_session_evidence`, `_find_email_like`, `_find_signup_form`, `_is_challenge`, `_looks_like_mfa`, `_pre_flight_checks`, `_pause_for_human`, `_human_pause`, `_type_like_human`, `_tick_checkbox_if_present`, `_nearby_text`, `_tick_required_agreements`, `_fill_login_flow`, `_tick_remember_me`, `_fill_signup_form`, `_submit_button`, `_submit`, `_click_next_step`, `_click_auth_link`, `_verify_after_login`, `_verify_after_signup`, `_shot`

## Functions

- `site_token(site: str | None)` (line 96) — 'linkedin.com' / 'Wellfound' -> 'WELLFOUND' style env prefix.
- `resolve_credentials(site: str | None=None)` (line 103) — Resolution order: 1. {SITE}_EMAIL + {SITE}_PASSWORD (per-site override) 2. EMAIL + PASSWORD (.env defaults) Raises MissingCredentials with an actionable message when absent. Never logs values.
- `_has_term(text: str, terms)` (line 275) — Return first matching term (lowercased text expected).
- `classify_intent(text: str, url: str='')` (line 284) — Classify a page's likely intent from visible text + URL. Returns one of: "mfa", "signup", "login", "unknown". (Challenges are checked separately via detect_challenge_terms.)
- `_count_hits(text: str, terms)` (line 307)
- `find_error_term(text: str, include_signup_errors: bool=False)` (line 312)
- `detect_challenge_terms(text: str, url: str='')` (line 321)
- `left_login_path(before: str, after: str)` (line 327) — True when we moved off a login-ish URL onto something else.
- `universal_login_fallback(context, page: Page, site: str, headless: bool=False)` (line 1248) — Drop-in rescue used by board adapters when their site-specific flow fails: runs the universal engine against whatever page is open.
- `start_persistent_context(user_data_dir: str | Path='data/browser_profile', headless: bool=False)` (line 1265) — DEPRECATED: This function is deprecated and now uses the MANDATORY Chrome profile. All browser operations must use the operator's main Chrome profile configured via JOBAGENT_BROWSER_USER_DATA_DIR and…

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__naukri|apps/jobboards/boards/naukri.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `EMAIL`
- `PASSWORD`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

