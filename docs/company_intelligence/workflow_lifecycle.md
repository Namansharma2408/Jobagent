---
kind: lifecycle
status: maintained
---

# Company targeting lifecycle

Implemented in `apps/company_intel/orchestration.py`. States persist on
`company_targeting_runs` (one row per company); every transition appends to
`company_targeting_events`.

```
DISCOVERED → ENRICHMENT_PENDING → ENRICHING → ENRICHED
  → QUALIFICATION_PENDING → QUALIFIED
  → PEOPLE_DISCOVERY_PENDING → PEOPLE_ENRICHED
  → OPPORTUNITIES_DISCOVERED → MATCHING_PENDING → TARGET_READY
  → ENGAGEMENT_IN_PROGRESS → MONITORING
plus: REJECTED · STALE · ENRICHMENT_FAILED · SOURCE_BLOCKED · MANUAL_REVIEW
```

Rules:
- State lives in the database (`CompanyTargetingRun` + append-only
  `CompanyTargetingEvent`), never only in process memory.
- Every transition is idempotent; resume after interruption picks up the
  last persisted state with a checkpoint cursor.
- A failed LinkedIn step never blocks job discovery or enrichment.
- Lower-confidence data never overwrites higher-confidence verified data
  (field-level provenance with confidence ranks).
