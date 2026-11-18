---
kind: source-module
source_path: apps/company_intel/sources/waas_browser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 666d294468e08bc3c311b3eb5b3289725882d7e1b0816123a4df30bf2b0f9824
---

# apps/company_intel/sources/waas_browser.py

> Work at a Startup (YC) browser session management — human-supervised access. This module mirrors the Indeed authorized-browser pattern (``apps.jobboards.boards.indeed``) but for WaaS: * Explicit opt-in via ``JOBAGENT_WAAS_AUTHORIZED_BROWSER=1``. * The operator logs in manually; the agent never types credentials. * Session state is classified from observable page evidence only. * Failures are expl…

Generated structural note. Source file is authoritative: `apps/company_intel/sources/waas_browser.py` (sha256 `666d294468e08bc3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/waas_browser.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 27247 bytes |
| Source sha256 | `666d294468e08bc3c311b3eb5b3289725882d7e1b0816123a4df30bf2b0f9824` |

## Entry points

- `WaasAccessBlocked` (public_class, line 39)
- `WaasSessionBlocked` (public_class, line 43)
- `WaasBrowserClosed` (public_class, line 62)
- `waas_authorized_browser_enabled` (public_function, line 70)
- `assert_live_waas_access_authorized` (public_function, line 76)
- `WaasSession` (public_class, line 155) — via `dataclass(frozen=True)`
- `has_waas_directory_data_page` (public_function, line 183)
- `classify_waas_session` (public_function, line 210)
- `WaasAuthOutcome` (public_class, line 289)
- `WaasAuthResult` (public_class, line 305) — via `dataclass`
- `run_interactive_waas_login` (public_function, line 409)
- `WaasAuthenticatedBrowser` (public_class, line 697)
- `waas_authenticated_browser` (public_function, line 799) — via `contextmanager`

## Classes

- `WaasAccessBlocked` (line 39) — inherits RuntimeError — Raised when a live WaaS browser flow is attempted while disabled.
- `WaasSessionBlocked` (line 43) — inherits RuntimeError — Raised when WaaS itself refuses the request (checkpoint, access denied, rate limit). Distinct from :class:`WaasAccessBlocked`: this means the *site* answered with a restriction, not that the code-lev…
  - methods: `__init__`
- `WaasBrowserClosed` (line 62) — inherits RuntimeError — Raised when the browser page is closed mid-run. The browser is visible in interactive mode, so the operator can close it. This is a state, not a failure: the source stops instead of retrying.
- `WaasSession` (line 155) — Classification of one rendered WaaS page.
  - methods: `is_usable`, `requires_manual_login`, `is_checkpoint`, `is_access_denied`, `is_rate_limited`
- `WaasAuthOutcome` (line 289) — inherits Enum — Explicit outcomes for the authentication flow.
- `WaasAuthResult` (line 305) — Result of the interactive authentication flow.
- `WaasAuthenticatedBrowser` (line 697) — Authenticated WaaS browser using either an isolated profile or CDP.
  - methods: `__init__`, `__enter__`, `__exit__`, `fetch`, `fetch_directory`, `fetch_company`, `fetch_job`, `page`, `context`

## Functions

- `waas_authorized_browser_enabled()` (line 70) — Browser mode requires an explicit environment opt-in.
- `assert_live_waas_access_authorized()` (line 76) — Raise unless authorized browser mode is explicitly enabled. The guard remains fail-closed by default. Enabling it is an operator decision and still does not authorize CAPTCHA bypass.
- `has_waas_directory_data_page(html: str, url: str)` (line 183) — Recognize the authenticated YC companies directory Inertia page.
- `classify_waas_session(url: str='', text: str='', title: str='', *, has_data_page: bool=False)` (line 210) — Classify a rendered WaaS page using explicit observable evidence. Explicit rate-limit, checkpoint, access-denied and login-wall evidence takes precedence over the presence of an Inertia data-page att…
- `_page_is_closed(page: Any)` (line 315) — Return True only when Playwright positively reports a closed page.
- `_load_page_with_session_check(page, url: str | None=None, *, navigate: bool=True, wait_selector: str='[data-page]', timeout_ms: int=30000, selector_timeout_ms: int=15000)` (line 323) — Navigate to or inspect the current page and classify its session. ``navigate=False`` is used while the operator is signing in. It prevents polling from repeatedly navigating away from an in-progress…
- `run_interactive_waas_login(*, headless: bool=False, auth_timeout_s: int=DEFAULT_AUTH_TIMEOUT_S, verification_poll_s: int=DEFAULT_VERIFICATION_POLL_S, directory_url: str='https://www.workatastartup.com/companies', cdp_url: str | None=None)` (line 409) — Run human-supervised WaaS authentication and verify the directory. The directory is opened once initially. During manual login, the current page is inspected without navigation. After authentication,…
- `_count_companies_in_html(html: str)` (line 674) — Count company cards using the currently verified directory selector. Returns zero when the expected card structure is absent.
- `waas_authenticated_browser(headless: bool | None=None, directory_url: str='https://www.workatastartup.com/companies', *, cdp_url: str | None=None)` (line 799) — Yield an authenticated WaaS browser. When cdp_url is provided, attach to an existing dedicated Chrome instance. Otherwise, use the configured shared browser profile.

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_waas_algolia|tests/test_waas_algolia.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `JOBAGENT_WAAS_AUTHORIZED_BROWSER`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

