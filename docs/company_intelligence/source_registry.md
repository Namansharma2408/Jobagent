---
kind: source_registry
status: maintained
evidence_type: verified_from_source
---

# Company Source Registry (ecosystem sources)

Analogous to `docs/knowledge_graph/SOURCE_REGISTRY.md` (jobs) and
`apps/discovery/models.JobSource` — but for **company** discovery.

| Provider | Source | `CompanySource.provider` | Access | Status |
| --- | --- | --- | --- | --- |
| workatastartup | YC Work at a Startup — company directory + company/job pages | `workatastartup` | Signed-in session from the fixed, account-verified JobAgent profile (manual site sign-in if required) | ✅ Parser + adapter implemented & fixture-tested; live fetch unverified (needs operator Waas sign-in) |

## workatastartup — contract

- **Adapter:** `apps/company_intel/sources/workatastartup.py::WorkAtAStartupAdapter`
- **Fetcher:** `apps/company_intel/sources/waas_site.py::waas_browser_fetcher`
  (Playwright via `apps.browser.manager.discovery_context`; pacing through
  `apps.pacing.controller` provider `workatastartup`; dialogs auto-dismissed
  via `install_dialog_guard`).
- **Extraction:** Inertia `data-page` JSON (company/job pages); server-rendered
  DOM cards for the directory page (empty `rawCompanies` in capture).
- **Auth:** Required. Detection-only on block pages (`SourceAccessBlocked`).
  Never bypassed.
- **Pagination:** Unverified — `list_directory` returns `incomplete=True`;
  no cursor is issued (`unsupported_cursor`).
- **Job routes:** discovery/matching only until the Waas apply destination is
  verified (see `architecture.md` §10).
- **Pacing:** `config/automation.yaml → providers.workatastartup`
  (4 req/min, burst 2, autonomy off).

## Future adapters (not implemented)

- `ycombinator.com/companies` — needs DOM evidence.
- Product Hunt / a16z / Sequoia portfolios — same contract, same models.
- LinkedIn stays a **people** source (`apps/outreach`), never a company adapter.

## Rules

1. One adapter per ecosystem; each owns DOM/auth/rate limits/error classes.
2. Adapters never write to the database; persistence lives in
   `apps/company_intel/discovery.py`.
3. `CompanySourceRecord.source_record_id` is source-scoped; the global
   company identity stays `apps.leadgen.Company.key`.
