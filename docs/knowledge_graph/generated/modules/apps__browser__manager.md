---
kind: source-module
source_path: apps/browser/manager.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 4f5e8d7fb8161ea3f54980a4a70aa1c26dba320c06599948172acf3085b7db1a
---

# apps/browser/manager.py

> Isolated browser profile manager. Two physically separate persistent profiles are used: * discovery — search/extract only, no application session * application — the user's authenticated profile, no discovery search The application profile defaults to the isolated JobAgent directory. When ``JOBAGENT_BROWSER_USER_DATA_DIR`` is set it points at a browser user-data root instead (for example a dedica…

Generated structural note. Source file is authoritative: `apps/browser/manager.py` (sha256 `4f5e8d7fb8161ea3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/manager.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20951 bytes |
| Source sha256 | `4f5e8d7fb8161ea3f54980a4a70aa1c26dba320c06599948172acf3085b7db1a` |

## Entry points

- `ProxyConfig` (public_class, line 33) — via `dataclass(frozen=True)`
- `discovery_proxy` (public_function, line 50)
- `application_proxy` (public_function, line 59)
- `discovery_context` (public_function, line 80) — via `contextmanager`
- `application_context` (public_function, line 92) — via `contextmanager`
- `application_page` (public_function, line 119) — via `contextmanager`
- `BrowserProfileStatus` (public_class, line 198) — via `dataclass(frozen=True)`
- `browser_profile_status` (public_function, line 224)
- `manual_signin_context` (public_function, line 289) — via `contextmanager`
- `assert_cdp_profile_is_dedicated` (public_function, line 383)
- `attach_cdp_context` (public_function, line 462) — via `contextmanager`

## Classes

- `ProxyConfig` (line 33)
  - methods: `as_playwright`
- `BrowserProfileStatus` (line 198) — Read-only description of the configured browser profile. Never contains secrets: no cookies, tokens, passwords or account material are read. It answers three operator questions: which user-data root/…
  - methods: `launchable`
- `_AgentTabContext` (line 420) — A view of the operator's browser that exposes only one page. A board closes its own page in ``stop()``. When the agent drives the operator's browser, the board must not close the operator's tab — clo…
  - methods: `__init__`, `pages`, `new_page`, `close`, `__getattr__`

## Functions

- `discovery_proxy()` (line 50)
- `application_proxy()` (line 59)
- `_clear_stale_lock(profile_dir: Path)` (line 68) — Remove a stale SingletonLock left by a crashed browser.
- `discovery_context(*, headless: bool | None=None)` (line 80) — Launch the discovery browser (separate profile).
- `application_context(*, headless: bool | None=None, profile_dir=None)` (line 92) — Launch the application browser (user's authenticated profile). When the ``JOBAGENT_BROWSER_USER_DATA_DIR`` configuration is set, the application role runs against that browser user-data root (a norma…
- `application_page(*, headless: bool | None=None)` (line 119) — Convenience: launch the application context and yield its first page.
- `_default_chrome_user_data_dirs()` (line 126) — OS-default Chrome/Chromium user-data roots. Chrome 136+ ignores ``--remote-debugging-port``/``--remote-debugging-pipe`` when the user-data directory is the default one, so Playwright can never attach…
- `_is_default_chrome_user_data_dir(path: Path)` (line 151)
- `_pid_alive(pid: int)` (line 159) — Best-effort liveness check that does not touch the process.
- `_chrome_profile_in_use(profile_root: Path)` (line 172) — Whether Chrome's SingletonLock points at a live process. Chrome stores the lock as a ``<hostname>-<pid>`` symlink. A dead local PID means the lock is stale and Chrome will take it over itself; we nev…
- `browser_profile_status()` (line 224) — Describe the currently configured browser profile (read-only).
- `manual_signin_context(*, headless: bool=False)` (line 289) — Open the configured dedicated profile visibly for manual sign-in. The operator completes the login in the real browser window; this helper never types credentials, never reads cookies and never modif…
- `_cdp_port(cdp_url: str)` (line 307) — The TCP port of a CDP endpoint URL, or None when it has none.
- `_user_data_dir_from_cmdline(raw: str)` (line 324) — The ``--user-data-dir`` value in one process command line. Chrome repacks its own ``argv`` into a single space-separated string, so the raw text is inspected as well as the NUL-separated parts.
- `_cdp_target_profile(cdp_port: int)` (line 343) — The ``--user-data-dir`` of the browser listening on ``cdp_port``. Read from the process table. The CDP endpoint itself does not expose the command line, so this is the only way to prove which profile…
- `_expected_profile_dir()` (line 373) — The profile the agent is allowed to drive.
- `assert_cdp_profile_is_dedicated(cdp_url: str)` (line 383) — Refuse to drive a browser that does not use the dedicated profile. The operator's everyday Chrome profile must never be automated (see ``docs/knowledge_graph/SAFETY_AND_POLICIES.md``). Attaching to a…
- `attach_cdp_context(cdp_url: str=CDP_DEFAULT_URL)` (line 462) — Drive a browser the operator already opened. The operator signs in and resolves challenges by hand in that window; the agent drives the *same* browser instead of launching a second one. Nothing about…
- `_launch(*, profile_dir, headless, proxy, role, force_legacy_profile=False)` (line 505)

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__inspect_indeed_surface|scripts/inspect_indeed_surface.py]] — evidence: `static_import`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `static_import`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `test_reference`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `test_reference`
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

