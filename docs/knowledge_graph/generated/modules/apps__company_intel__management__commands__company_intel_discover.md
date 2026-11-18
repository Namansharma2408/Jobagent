---
kind: source-module
source_path: apps/company_intel/management/commands/company_intel_discover.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: d75dd7f92ef8bf76c3ea73935abcfb64e1d822028cf659202ccea39a3b9c3c14
---

# apps/company_intel/management/commands/company_intel_discover.py

> YC/Waas company discovery (Phase 1). Examples: # Offline: parse a saved directory capture (no network, no browser) python manage.py company_intel_discover --from-file capture.html --dry-run # Live: fetch the Waas directory through the discovery browser profile. # Requires a one-time manual Waas sign-in inside the discovery profile. python manage.py company_intel_discover --limit 25 # Live + hydra…

Generated structural note. Source file is authoritative: `apps/company_intel/management/commands/company_intel_discover.py` (sha256 `d75dd7f92ef8bf76…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/management/commands/company_intel_discover.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14484 bytes |
| Source sha256 | `d75dd7f92ef8bf76c3ea73935abcfb64e1d822028cf659202ccea39a3b9c3c14` |

## Entry points

- `Command` (public_class, line 47)
- `company_intel_discover` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 47) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_run_interactive`, `_display_result`, `_probe_source_access`, `_collect_live`, `_run`, `_sighting_dict`

## Functions

- None.

## Imports (first-party)

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`

## Dependents

- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `JOBAGENT_WAAS_AUTHORIZED_BROWSER`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

