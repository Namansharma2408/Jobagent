---
kind: source-module
source_path: apps/jobboards/remote_filter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 5717b3bea92feab3c44afc72d8b27f7b16cbdb5146e1e2d16d9ad68541f4116d
---

# apps/jobboards/remote_filter.py

Generated structural note. Source file is authoritative: `apps/jobboards/remote_filter.py` (sha256 `5717b3bea92feab3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/remote_filter.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13924 bytes |
| Source sha256 | `5717b3bea92feab3c44afc72d8b27f7b16cbdb5146e1e2d16d9ad68541f4116d` |

## Entry points

- `RemoteOnlyRejection` (public_class, line 145)
- `extract_remote_region` (public_function, line 149)
- `authorized_work_countries` (public_function, line 168)
- `remote_region_is_eligible` (public_function, line 204)
- `remote_only_enabled` (public_function, line 252) — via `lru_cache(maxsize=1)`
- `disable_for_tests` (public_function, line 278)
- `is_remote_text` (public_function, line 286)
- `is_onsite_text` (public_function, line 296)
- `is_remote_job` (public_function, line 306)
- `check_job_remote` (public_function, line 348)
- `is_onsite_demand_question` (public_function, line 387)
- `is_preference_question` (public_function, line 399)
- `is_location_question` (public_function, line 411)
- `check_question_remote` (public_function, line 427)

## Classes

- `RemoteOnlyRejection` (line 145) — inherits RuntimeError — Raised when a job or question violates remote-only policy.

## Functions

- `extract_remote_region(title: str='', location: str='')` (line 149) — Return explicit remote status and a region only when the listing says one. A bare "Remote" label remains region="unspecified"; it is never treated as worldwide eligibility.
- `authorized_work_countries(profile: dict[str, Any] | None)` (line 168) — Read only explicit country-specific work-authorization facts.
- `remote_region_is_eligible(remote_region: str, authorized_countries: set[str])` (line 204) — Require a known region compatible with explicit authorization facts.
- `remote_only_enabled(config_path: Path | str=CONFIG_PATH)` (line 252)
- `disable_for_tests()` (line 278)
- `is_remote_text(text: str)` (line 286)
- `is_onsite_text(text: str)` (line 296)
- `is_remote_job(title: str, location: str='', description: str='')` (line 306) — Decide whether a job posting satisfies the remote-only policy. Rules: 1. Anything explicitly onsite/hybrid/relocation is ALWAYS rejected, even if it also mentions remote. 2. Otherwise the job must ca…
- `check_job_remote(title: str, location: str='', description: str='', source: str='', enabled: bool | None=None)` (line 348) — Gatekeeper for job postings. Raises RemoteOnlyRejection when remote-only mode is enabled and the job is not verifiably remote.
- `is_onsite_demand_question(question: str)` (line 387)
- `is_preference_question(question: str)` (line 399)
- `is_location_question(question: str)` (line 411) — Broad detector: is this question about location / work-mode at all, either as a demand on the candidate or as a preference question?
- `check_question_remote(question: str)` (line 427) — Gatekeeper for individual form questions. Two tiers: 1. Strong onsite-demand phrasings ("must work from our Bangalore office", "onsite only in Berlin", "requires daily presence at office", "you will…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__jobboards__boards__ats|apps/jobboards/boards/ats.py]] — evidence: `static_import`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__naukri|apps/jobboards/boards/naukri.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/search_config.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

