---
kind: source-module
source_path: apps/browser/manager.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: b55855826b5e70c804e712b753956d8d3d4aeb5c4a1049b4182fa531e159057f
---

# apps/browser/manager.py

> Shared persistent browser profile manager. Every browser workflow uses the fixed, identity-verified profile under ``data/browser_profile``. Chrome's default profile is never used. Proxy configuration is optional and comes from ``apps.core.config``. Never log cookies, storage, or credentials.

Generated structural note. Source file is authoritative: `apps/browser/manager.py` (sha256 `b55855826b5e70c8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/manager.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8446 bytes |
| Source sha256 | `b55855826b5e70c804e712b753956d8d3d4aeb5c4a1049b4182fa531e159057f` |

## Entry points

- `mandatory_browser_context` (public_function, line 27) — via `contextmanager`
- `ProxyConfig` (public_class, line 39) — via `dataclass(frozen=True)`
- `discovery_proxy` (public_function, line 56)
- `application_proxy` (public_function, line 65)
- `discovery_context` (public_function, line 75) — via `contextmanager`
- `application_context` (public_function, line 85) — via `contextmanager`
- `shared_browser_context` (public_function, line 103) — via `contextmanager`
- `application_page` (public_function, line 114) — via `contextmanager`
- `BrowserProfileStatus` (public_class, line 122) — via `dataclass(frozen=True)`
- `browser_profile_status` (public_function, line 147)
- `install_dialog_guard` (public_function, line 189)

## Classes

- `ProxyConfig` (line 39)
  - methods: `as_playwright`
- `BrowserProfileStatus` (line 122) — Read-only description of the configured browser profile. Never contains secrets: no cookies, tokens, passwords or account material are read. It answers three operator questions: which user-data root/…

## Functions

- `mandatory_browser_context(*, headless: bool | None=None)` (line 27) — Compatibility entry point for application workflows. New code should choose ``discovery_context`` or ``application_context`` explicitly to make workflow intent clear; both use the same profile.
- `discovery_proxy()` (line 56)
- `application_proxy()` (line 65)
- `discovery_context(*, headless: bool | None=None)` (line 75) — Launch discovery in the shared configured browser profile.
- `application_context(*, headless: bool | None=None, profile_dir=None)` (line 85) — Launch the application browser in the shared configured profile. ``profile_dir`` remains accepted for compatibility, but cannot redirect a workflow to another browser profile.
- `shared_browser_context(*, headless: bool=False, verify: bool=True, role: str='application')` (line 103) — The sole sanctioned way to acquire a JobAgent browser context.
- `application_page(*, headless: bool | None=None)` (line 114) — Convenience: launch the application context and yield its first page.
- `browser_profile_status()` (line 147) — Describe the fixed browser profile and its cached identity (read-only).
- `install_dialog_guard(page)` (line 189) — Dismiss blocking JavaScript dialogs without submitting forms.
- `_launch_shared(*, headless: bool, role: str, verify: bool)` (line 208)

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__browser__login|apps/browser/login.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[dryrun_job|dryrun_job.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__collect_career_forms|scripts/collect_career_forms.py]] — evidence: `static_import`
- [[scripts__inspect_indeed_surface|scripts/inspect_indeed_surface.py]] — evidence: `static_import`
- [[scripts__run_form_fixtures|scripts/run_form_fixtures.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `static_import`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `static_import`
- [[tests__test_dialog_guard|tests/test_dialog_guard.py]] — evidence: `static_import`

## Related tests

- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `test_reference`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `test_reference`
- [[tests__test_dialog_guard|tests/test_dialog_guard.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

