---
kind: source-module
source_path: apps/browser/profile_policy.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 6815b8592f648353adc2b7075bbc13e05cd9d55cc10a92742d6b2e60afba01df
---

# apps/browser/profile_policy.py

> Fail-closed policy for JobAgent's sole persistent Chrome profile.

Generated structural note. Source file is authoritative: `apps/browser/profile_policy.py` (sha256 `6815b8592f648353…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/profile_policy.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4272 bytes |
| Source sha256 | `6815b8592f648353adc2b7075bbc13e05cd9d55cc10a92742d6b2e60afba01df` |

## Entry points

- `BrowserProfileError` (public_class, line 24)
- `ProfileMissingError` (public_class, line 28)
- `ProfileInUseError` (public_class, line 32)
- `ForbiddenProfileError` (public_class, line 36)
- `WrongAccountError` (public_class, line 40)
- `profile_dir` (public_function, line 44)
- `marker_path` (public_function, line 49)
- `default_chrome_dirs` (public_function, line 53)
- `is_locked` (public_function, line 94)
- `assert_no_env_override` (public_function, line 103)
- `assert_profile_launchable` (public_function, line 120)

## Classes

- `BrowserProfileError` (line 24) — inherits RuntimeError — Base error for a browser profile that must not be used.
- `ProfileMissingError` (line 28) — inherits BrowserProfileError — The required profile directory does not exist.
- `ProfileInUseError` (line 32) — inherits BrowserProfileError — Chrome already holds the required profile lock.
- `ForbiddenProfileError` (line 36) — inherits BrowserProfileError — A default or redirected browser profile was requested.
- `WrongAccountError` (line 40) — inherits BrowserProfileError — The required Google account could not be verified.

## Functions

- `profile_dir()` (line 44) — Return the one allowed profile directory as an absolute path.
- `marker_path()` (line 49)
- `default_chrome_dirs()` (line 53)
- `_clear_stale_lock(path: Path)` (line 62) — Remove Chrome's lock files when their owner provably died. ``SingletonLock`` is a symlink to ``<hostname>-<pid>``. Only when the host is this machine and that pid no longer exists is the lock stale (…
- `is_locked(path: Path)` (line 94) — Check Chrome's lock paths without following dangling symlinks.
- `assert_no_env_override()` (line 103)
- `assert_profile_launchable(*, require_exists: bool=True)` (line 120) — Validate every invariant before starting Chrome.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__core__management__commands__jobagent_health|apps/core/management/commands/jobagent_health.py]] — evidence: `static_import`
- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `static_import`
- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `static_import`
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `static_import`

## Related tests

- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `test_reference`
- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `test_reference`
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

