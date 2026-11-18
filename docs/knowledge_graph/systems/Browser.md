---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Browser and profile management

Browser access is centralized on one fixed profile, verified for the required
Google account before workflows proceed.

## Modules

| Module | Role |
| --- | --- |
| `apps/browser/manager.py` | Sole Playwright context launch and lifecycle |
| `apps/browser/profile_policy.py` | Fixed profile path, lock checks, and forbidden-override errors |
| `apps/browser/identity.py` | Required account verification and six-hour marker |
| `apps/browser/login.py` | Manual sign-in through plain Chrome |
| `apps/browser/browser.py` | `BrowserExecutor` — structured action execution. **Not currently called** (see [[docs/knowledge_graph/KNOWN_ISSUES]] #K5) |
| `apps/browser/validator.py` | `ActionValidator` — validates a proposed action against the observed page state |
| `apps/browser/dom.py` | Semantic DOM extraction: `observe(page)`, `extract_application_controls`, `extract_navigation_controls`, `extract_form_fields`, `detect_security`, `detect_confirmation`, `classify_page` |
| `apps/browser/detector.py` | Page classification: `is_security_challenge`, `is_search_page`, `find_easy_apply`, `find_external_apply`, `has_application_dialog`, `is_review_page`, `is_submitted`, `detect_state` |
| `apps/browser/state.py` | Typed page-state records: `WorkflowState`, `Candidate`, `Control`, `NavigationControl`, `PageState` |
| `apps/authagent/auth.py` | `LinkedInAuth` — LinkedIn-specific login |
| `apps/authagent/auth_universal.py` | `UniversalAuth` — generic login/signup engine + `universal_login_fallback()` |

## Fixed, verified profile

Every browser context uses `<repository>/data/browser_profile`, Chrome's
`Default` profile directory, and the required account
`namansharma.techwork@gmail.com`. Profile paths and profile directories are
not configurable. `apps/browser/profile_policy.py` rejects redirecting
environment overrides, Chrome's default user-data directories, missing
profiles, and Chrome locks.

`apps/browser/manager.py:shared_browser_context()` is the only Playwright
context launch point. It launches system Chrome with
`--password-store=basic` and calls `apps/browser/identity.py` before yielding
the context. A successful account check is cached in
`data/browser_profile/.jobagent_profile.json` for six hours. Failures close
the browser context and abort the command. Login stays manual:
`--browser-login` opens plain Chrome from `apps/browser/login.py`, then
verifies the account. `--discovery-browser-login` is an alias. There is no
CDP attach route.

`browser_profile_status()` reports the fixed path, executable/channel,
existence, default-directory check, lock state, launchability, marker email
and age, and required email. It does not read cookies or page content.
`discovery_context()`, `application_context()`, and
`mandatory_browser_context()` are compatibility wrappers around
`shared_browser_context()`.

Headless defaults remain workflow-specific. Per-role proxy settings remain
supported, but cannot change the profile or Chrome channel.

## Proxy configuration

`ProxyConfig`, `discovery_proxy()` and `application_proxy()` read the
proxy settings from configuration. `ProxyConfig.as_playwright()` converts
the config into Playwright's format.

## Security-challenge detection

Two independent detectors:

- `apps/browser/detector.is_security_challenge(page)` — validates that
  the page contains **actual challenge content**, not merely a
  challenge-looking URL.
- `apps/applications/easy_apply.security_check(page)` — deliberately
  conservative; it refuses to interact with a page that may require
  manual help.

Both raise or return a signal that stops the flow. **There is no CAPTCHA
solving anywhere in this repository.** See
[[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S10.

## Authentication

`apps/authagent/auth_universal.py` resolves credentials in this order:

1. `{SITE}_EMAIL` + `{SITE}_PASSWORD` (per-site override, e.g.
   `LINKEDIN_EMAIL`)
2. `EMAIL` + `PASSWORD` (the `.env` defaults)

`site_token(site)` converts a host into the env-var prefix
(`linkedin.com` → `LINKEDIN`, `Wellfound` → `WELLFOUND`).

Failure modes are explicit exceptions: `MissingCredentials` and
`AuthChallengeRequired` (a challenge appeared while running headless).

`UniversalAuth` also pauses for a human (`_pause_for_human`,
`_human_pause`) instead of trying to defeat a challenge, and it types
like a human (`_type_like_human`).

`universal_login_fallback(context, page, site, headless)` is the rescue
path used by board adapters when their site-specific flow fails.

## What the browser layer must never do

- Never type credentials into a form for a session that is already
  signed in — the persistent profile holds the session.
- Never write the LinkedIn password into `config/profile.json`.
- Never interact with a challenge page.
- Never run a submission the surrounding code has not authorised
  (`auto_submit` guards in `apps/browser/browser.py:204`,
  `apps/applications/application.py:2109` and every board adapter).
- Never point a default discovery run at the operator's authenticated
  application session. The authorized Indeed mode uses a dedicated
  automation copy and never the everyday Chrome profile.

## Related

- [[docs/knowledge_graph/systems/Pacing-and-Retries]] — the pacing applied around browser
  actions.
- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S9, #S10.
- `docs/browser_profile.md` — the operator-facing profile document.
- [[docs/knowledge_graph/sources/LinkedIn]] — the board that depends on this subsystem most.
