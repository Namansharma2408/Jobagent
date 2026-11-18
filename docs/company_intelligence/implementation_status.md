---
kind: implementation_status
status: maintained
date: 2026-11-03
---

# Implementation status

## Phase 0 — audit — ✅ complete
`dom_evidence_report.md`, `architecture.md`, `implementation_plan.md` and the
supporting notes below.

## Phase 1 — YC/Waas discovery — ✅ complete (offline/fixture-verified)
- `apps/company_intel` Django app; migrations `0001_initial`–`0005` applied to
  `data/jobagent.db`.
- Adapter contract + Waas adapter (directory + company/job detail), parsers
  (Inertia `data-page` JSON first, DOM fallback).
- `manage.py company_intel_discover` (`--from-file`, `--from-detail-file`,
  `--company-details`, `--ingest-jobs`, `--enrich`, `--dry-run`, `--limit`,
  `--validate-access`).
- 22 tests; dry-run on capture: 8 companies / 14 jobs, zero writes.

## Phase 2 — enrichment & job integration — ✅ complete
- `CompanyEnrichment`, `CompanySignal`, `CompanyJobOpportunity`,
  `JobSourceReference` (migration `0002`).
- `enrichment.py` — homepage → careers/about/team/sitemap → ATS detection
  (greenhouse/lever/ashby auto-register `JobSource`+`ATSCompany`; workday/
  workable/breezy/recruitee detected, recorded as unsupported). robots.txt
  honored; paced via `companysites` (automation.yaml, 6 rpm, autonomy off).
- `opportunities.py` — Waas sightings → `DiscoveredJob(provider="workatastartup")`
  via existing `upsert_job`; canonical fingerprint
  `sha256(company|norm_title|norm_location)`; multi-source references.
- 18 tests.

## Phase 3 — qualification — ✅ complete
- `qualification.py` — weights/thresholds/keywords/eligibleCountries from
  `config/automation.yaml → companyIntel` (via new `AutomationConfig.extra`
  pass-through; additive, no behavior change). Hard gates before score:
  `no_verified_hiring_signal`, `location_ineligible`, `no_relevant_roles`.
- `PRIORITY_A`/`PRIORITY_B`/`REVIEW_REQUIRED`/`REJECTED` persisted in
  `company_qualifications` + append-only `company_score_history` (`0003`).
- `manage.py company_intel_qualify` (`--all` / `--company`).
- 7 tests.

## Phase 4 — people intelligence — ✅ complete
- `CompanyEmployment` (`0004`): time-bound person↔company association with
  confidence, source, role category; stale associations auto-closed.
- `people.py` — Waas founders (LinkedIn URLs from the company page) →
  leadgen `Contact` + employment; ranked candidates from the existing
  `PeopleCandidateStore` (classified/queued) → contacts/employments.
  Live LinkedIn browsing unchanged (`main.py --people-outreach`).
- `manage.py company_intel_people` (`--company/--all`, `--promote-store`,
  `--dry-run`).
- 5 tests.

## Phase 5 — targeting orchestrator — ✅ complete
- `CompanyTargetingRun`, `CompanyTargetingEvent`,
  `OutreachCompanyAssociation` (`0005`).
- `orchestration.py` — resumable DISCOVERED→…→TARGET_READY lifecycle;
  failure containment per step; `--dry-run` fully rolled back.
- Matching step re-scores ACTIVE opportunities' `DiscoveredJob` rows with the
  existing `score_job` (no status changes, no claims — queue promotion stays
  with the engine/worker).
- Outreach associations proposed, draft-only, strategy by role category,
  respect `opt_out`/`do_not_contact`; never sent automatically.
- `ENGAGEMENT_IN_PROGRESS`/`MONITORING` entered manually by the operator.
- `manage.py company_intel_targeting` (`--company/--all`, `--status`,
  `--dry-run`).
- 7 tests.

## Phase 6 — dashboard — ✅ complete
- Read-only JSON APIs under `/admin/api/company-intel/` (`overview/`,
  `explorer/`, `detail/<uuid>/`).
- "Company Intelligence (YC)" panel in `templates/admin/index.html`: tracked /
  verified-hiring / priority A/B / needs-enrichment stats, priority queue,
  recent discoveries, filterable explorer (batch/industry/hiring/search).
- 5 tests (incl. `/admin/` render smoke test).

## Test baseline (2026-11-03)
- New company-intel tests: **64/64 pass**.
- `make test-fast`: 6 failed / 1489 passed — the 6 failures are the operator's
  in-flight `config/knowledge.json`/`profile.json` edits (pre-existing; A/B
  verified at HEAD → 63/63 pass). Not caused by this work.
- Honest limitation: live runs (Waas browsing, LinkedIn people discovery,
  outreach) not executed — no Waas session in the shared browser profile, and no
  operator data should be written outside the operator's intent.
