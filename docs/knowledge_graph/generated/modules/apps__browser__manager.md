---
kind: source-module
source_path: apps/browser/manager.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: f2fdb824e4bfdeb5c20c3e6541e46b6c726c364169b5a0c10ca01af306334214
---

# apps/browser/manager.py

> Isolated browser profile manager. Two physically separate persistent profiles are used: * discovery — search/extract only, no application session * application — the user's authenticated profile, no discovery search The application profile defaults to the isolated JobAgent directory. When ``JOBAGENT_BROWSER_USER_DATA_DIR`` is set it points at a browser user-data root instead (for example a dedica…

Generated structural note. Source file is authoritative: `apps/browser/manager.py` (sha256 `f2fdb824e4bfdeb5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/manager.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 21925 bytes |
| Source sha256 | `f2fdb824e4bfdeb5c20c3e6541e46b6c726c364169b5a0c10ca01af306334214` |

## Entry points

- `mandatory_browser_context` (public_function, line 33) — via `contextmanager`
- `ProxyConfig` (public_class, line 44) — via `dataclass(frozen=True)`
- `discovery_proxy` (public_function, line 61)
- `application_proxy` (public_function, line 70)
- `discovery_context` (public_function, line 91) — via `contextmanager`
- `application_context` (public_function, line 103) — via `contextmanager`
- `application_page` (public_function, line 130) — via `contextmanager`
- `BrowserProfileStatus` (public_class, line 209) — via `dataclass(frozen=True)`
- `browser_profile_status` (public_function, line 235)
- `manual_signin_context` (public_function, line 300) — via `contextmanager`
- `assert_cdp_profile_is_dedicated` (public_function, line 394)
- `attach_cdp_context` (public_function, line 473) — via `contextmanager`
- `install_dialog_guard` (public_function, line 515)

## Classes

- `ProxyConfig` (line 44)
  - methods: `as_playwright`
- `BrowserProfileStatus` (line 209) — Read-only description of the configured browser profile. Never contains secrets: no cookies, tokens, passwords or account material are read. It answers three operator questions: which user-data root/…
  - methods: `launchable`
- `_AgentTabContext` (line 431) — A view of the operator's browser that exposes only one page. A board closes its own page in ``stop()``. When the agent drives the operator's browser, the board must not close the operator's tab — clo…
  - methods: `__init__`, `pages`, `new_page`, `close`, `__getattr__`

## Functions

- `mandatory_browser_context(*, headless: bool | None=None)` (line 33) — Compatibility entry point for application workflows. New code should choose ``discovery_context`` or ``application_context`` explicitly so browser sessions remain isolated.
- `discovery_proxy()` (line 61)
- `application_proxy()` (line 70)
- `_clear_stale_lock(profile_dir: Path)` (line 79) — Remove a stale SingletonLock left by a crashed browser.
- `discovery_context(*, headless: bool | None=None)` (line 91) — Launch the discovery browser (separate profile).
- `application_context(*, headless: bool | None=None, profile_dir=None)` (line 103) — Launch the application browser (user's authenticated profile). When the ``JOBAGENT_BROWSER_USER_DATA_DIR`` configuration is set, the application role runs against that browser user-data root (a norma…
- `application_page(*, headless: bool | None=None)` (line 130) — Convenience: launch the application context and yield its first page.
- `_default_chrome_user_data_dirs()` (line 137) — OS-default Chrome/Chromium user-data roots. Chrome 136+ ignores ``--remote-debugging-port``/``--remote-debugging-pipe`` when the user-data directory is the default one, so Playwright can never attach…
- `_is_default_chrome_user_data_dir(path: Path)` (line 162)
- `_pid_alive(pid: int)` (line 170) — Best-effort liveness check that does not touch the process.
- `_chrome_profile_in_use(profile_root: Path)` (line 183) — Whether Chrome's SingletonLock points at a live process. Chrome stores the lock as a ``<hostname>-<pid>`` symlink. A dead local PID means the lock is stale and Chrome will take it over itself; we nev…
- `browser_profile_status()` (line 235) — Describe the currently configured browser profile (read-only).
- `manual_signin_context(*, headless: bool=False)` (line 300) — Open the configured dedicated profile visibly for manual sign-in. The operator completes the login in the real browser window; this helper never types credentials, never reads cookies and never modif…
- `_cdp_port(cdp_url: str)` (line 318) — The TCP port of a CDP endpoint URL, or None when it has none.
- `_user_data_dir_from_cmdline(raw: str)` (line 335) — The ``--user-data-dir`` value in one process command line. Chrome repacks its own ``argv`` into a single space-separated string, so the raw text is inspected as well as the NUL-separated parts.
- `_cdp_target_profile(cdp_port: int)` (line 354) — The ``--user-data-dir`` of the browser listening on ``cdp_port``. Read from the process table. The CDP endpoint itself does not expose the command line, so this is the only way to prove which profile…
- `_expected_profile_dir()` (line 384) — The profile the agent is allowed to drive.
- `assert_cdp_profile_is_dedicated(cdp_url: str)` (line 394) — Refuse to drive a browser that does not use the dedicated profile. The operator's everyday Chrome profile must never be automated (see ``docs/knowledge_graph/SAFETY_AND_POLICIES.md``). Attaching to a…
- `attach_cdp_context(cdp_url: str=CDP_DEFAULT_URL)` (line 473) — Drive a browser the operator already opened. The operator signs in and resolves challenges by hand in that window; the agent drives the *same* browser instead of launching a second one. Nothing about…
- `install_dialog_guard(page)` (line 515) — Dismiss blocking JavaScript dialogs without submitting forms.
- `_launch(*, profile_dir, headless, proxy, role, force_legacy_profile=False)` (line 534)

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[dryrun_job|dryrun_job.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__inspect_indeed_surface|scripts/inspect_indeed_surface.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `static_import`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `static_import`
- [[tests__test_dialog_guard|tests/test_dialog_guard.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `test_reference`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `test_reference`
- [[tests__test_dialog_guard|tests/test_dialog_guard.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `LOCALAPPDATA`
- `XDG_CONFIG_HOME`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

