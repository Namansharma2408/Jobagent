---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Browser and profile management

Everything that drives a real browser, and the two-profile separation
that keeps discovery out of the operator's authenticated session.

## Modules

| Module | Role |
| --- | --- |
| `apps/browser/manager.py` | Persistent context lifecycle, profile selection, proxy config, stale-lock handling |
| `apps/browser/browser.py` | `BrowserExecutor` — structured action execution. **Not currently called** (see [[docs/knowledge_graph/KNOWN_ISSUES]] #K5) |
| `apps/browser/validator.py` | `ActionValidator` — validates a proposed action against the observed page state |
| `apps/browser/dom.py` | Semantic DOM extraction: `observe(page)`, `extract_application_controls`, `extract_navigation_controls`, `extract_form_fields`, `detect_security`, `detect_confirmation`, `classify_page` |
| `apps/browser/detector.py` | Page classification: `is_security_challenge`, `is_search_page`, `find_easy_apply`, `find_external_apply`, `has_application_dialog`, `is_review_page`, `is_submitted`, `detect_state` |
| `apps/browser/state.py` | Typed page-state records: `WorkflowState`, `Candidate`, `Control`, `NavigationControl`, `PageState` |
| `apps/authagent/auth.py` | `LinkedInAuth` — LinkedIn-specific login |
| `apps/authagent/auth_universal.py` | `UniversalAuth` — generic login/signup engine + `universal_login_fallback()` |

## Shared profile

`apps/browser/manager.py` uses one persistent Chrome profile for every
workflow:

| Profile | Config field | Default directory | Purpose |
| --- | --- | --- | --- |
| **discovery and application** | `settings.application_profile_dir` (`JOBAGENT_APPLICATION_PROFILE`) | `data/browser_profile` | The operator's authenticated session, shared across workflows |

`discovery_context()` and `application_context()` both launch the configured
shared profile. `application_page()` yields the first page of the context.

`application_context(headless=..., profile_dir=...)` accepts the old
`profile_dir` argument for compatibility, but ignores a different path.

`JOBAGENT_BROWSER_USER_DATA_DIR` (`settings.browser_user_data_dir`)
points every browser role at a browser user-data root. Chrome 136+ blocks remote debugging against
the *default* Chrome directory, which is why
`manager._is_default_chrome_user_data_dir()` refuses it explicitly.

Headless defaults differ by role: `settings.discovery_headless` is `True`,
`settings.application_headless` is `False`.

Other settings in the same block: `browser_type`,
`browser_executable_path`, `browser_channel`,
`browser_profile_directory`, and the per-role proxy settings
(`DISCOVERY_PROXY_SERVER` / `APPLICATION_PROXY_SERVER` and their
credentials).

Helpers worth knowing about:

- `browser_profile_status()` returns a `BrowserProfileStatus` snapshot
  (the configured directory, the profile in use, the headless flag).
  It is read-only and never contains secrets — no cookies, tokens,
  passwords or account material.
- `manual_signin_context(headless=False)` opens the configured shared
  profile **visibly** for a manual sign-in. The operator completes the
  login in the real browser window; the helper never types credentials,
  never reads cookies and never modifies the session.
- `manual_discovery_signin_context(headless=False)` is a compatibility alias
  for the shared manual sign-in context.
- `_clear_stale_lock(profile_dir)` — removes a `SingletonLock` left by a
  crashed browser.
- `_chrome_profile_in_use(profile_root)` — checks whether Chrome's lock
  symlink points at a live process, so a real browser is never disturbed.
- `_launch(*, profile_dir, headless, proxy, role, force_legacy_profile)`
  — the single launch path, tagged with the role so the logs show which
  profile is in use.
- `browser_profile_status()` — a **read-only** description of the
  configured profile (user-data root, profile directory, resolved profile
  path, executable, channel, existence, default-directory check, lock
  state, and a human-readable `blocker`). It reads no cookies, tokens,
  passwords or account material.
- `manual_signin_context(headless=False)` — opens the configured
  application profile in a visible window so the operator can sign in by
  hand. It never types a credential.

Application helpers are surfaced as `python main.py --browser-profile-status`
and `python main.py --browser-login`. The discovery sign-in command remains
as an alias, and all commands use the same configured account profile.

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
