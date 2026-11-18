---
kind: implementation_plan
status: maintained
---

# Implementation Plan & Status

Legend: ✅ done · 🚧 in progress · ⬜ pending · ⛔ blocked (documented)

## Phase 0 — Repository audit & DOM evidence — ✅ 2026-11-03
- ✅ Repo audited (models, discovery, outreach, pacing, admin dashboard, migrations, tests)
- ✅ DOM evidence analyzed (`dom_evidence_report.md`)
- ✅ Integration architecture (`architecture.md`)
- ✅ Baseline check: `manage.py check` clean; DB migrated; existing `ycombinator/` captures
  unsurpassed (no manifest.json provided — capture notes live in dom_evidence_report.md)

## Phase 1 — YC/Waas discovery — 🚧
- ⬜ `apps/company_intel` Django app + `0001_initial` migration (`CompanySource`, `CompanySourceRecord`)
- ⬜ `sources/base.py` — `CompanySourceAdapter` contract (ecosystem-agnostic)
- ⬜ `sources/parsing.py` — `data-page` extraction + HTML fallback
- ⬜ `sources/workatastartup.py` — directory + company detail + job parsing (sanitized fixtures)
- ⬜ `discovery.py` — sighting → `leadgen.Company` resolution, provenance records, checkpoint/resume
- ⬜ `python manage.py company_intel_discover` command (`--limit`, `--dry-run` default safe)
- ⬜ Fixture tests (directory/company/job parsers, missing fields, dedup, resume)

## Phase 2 — Company enrichment — ✅
- ✅ `0002_enrichment` migration (`CompanyEnrichment`, `CompanySignal`, `CompanyJobOpportunity`, `JobSourceReference`)
- ✅ Website/careers/ATS detection (requests-based, paced via `companysites`; robots.txt honored)
- ✅ Waas jobs → `DiscoveredJob(provider="workatastartup")` through `upsert_job`
- ✅ canonical fingerprint + `JobSourceReference` provenance

## Phase 3 — Qualification — ✅
- ✅ Configurable scoring (`companyIntel` in `config/automation.yaml`), hard rejection gates
- ✅ `0003_qualification` (`CompanyQualification`, `CompanyScoreHistory`)

## Phase 4 — People intelligence — ✅
- ✅ Founder associations from Waas detail pages; promotion of existing
  people-workflow candidates; `0004_employment` (`CompanyEmployment`)

## Phase 5 — Targeting orchestrator — ✅
- ✅ `0005_targeting` (`CompanyTargetingRun`, `CompanyTargetingEvent`,
  `OutreachCompanyAssociation`); lifecycle DISCOVERED→TARGET_READY + manual
  ENGAGEMENT/MONITORING; idempotent resume; dry-run rollback; no direct submits

## Phase 6 — Frontend — ✅
- ✅ Admin registrations + `/admin/api/company-intel/` APIs; dashboard section in
  `templates/admin/index.html` (stats, priority queue, recent, explorer)

## Phase 7 — Hardening — 🚧
- ⬜ Regression (`make test-fast && make test-contract`), integration profile for new flows,
  knowledge-graph rebuild + `check`, docs (`testing.md`, `implementation_status.md`), README

## Explicit non-goals / blocked items
- ⛔ `ycombinator.com/companies` (main YC directory) — no DOM evidence provided; Waas is the
  implemented ecosystem adapter. A second adapter ships only after evidence exists.
- ⛔ Live directory pagination — unverified; live browser validation required before claiming
  full-directory coverage.
- ⛔ Waas application route — unverified destination; Waas jobs are discovery/matching only
  until verified; applications always require the existing readiness gate + per-job approval.
