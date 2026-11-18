---
kind: scoring
status: maintained
---

# Company scoring & qualification

Implemented in `apps/company_intel/qualification.py`.

- Weights in `config/automation.yaml` under a new `companyIntel` section:
  hiring activity 25% · role relevance 25% · credibility 20% ·
  compensation/quality 10% · location eligibility 10% · company activity 10%.
- Hard rejection gates (expired job, duplicate opportunity, ineligible
  location/work-authorization, suspicious endpoint, incompatible role) run
  **before** the weighted score.
- Statuses: `PRIORITY_A` · `PRIORITY_B` · `REVIEW_REQUIRED` · `REJECTED`,
  persisted in `company_qualifications` (one row per company, current verdict)
  with a full evidence breakdown and append-only `company_score_history`.
- Hard gates (pre-score): `no_verified_hiring_signal`, `location_ineligible`
  (when `eligibleCountries` configured), `no_relevant_roles` (when opportunities
  exist but none match `targetRoleKeywords`).
- Known limits: comp signal is binary (disclosed vs not); batch-age decay is
  heuristic; geography matching is synonym-based, not a geocoder.
- Company qualification is separate from job matching.
- Waas `is_hiring` badge alone never yields `ACTIVE_HIRING` — it requires a
  `visible`, unexpired `DiscoveredJob` or an equivalent verified signal.
