# Evidence Governance — Candidate Intelligence Phase 2A

**Date:** 2026-11-03
**Status:** Baseline established, gaps identified

---

## Evidence Architecture

### Three-Layer Evidence Model

```
┌─────────────────────────────────────────────────────────────┐
│  CANDIDATE PROFILE (Structured, Authoritative)             │
│  - Identity, Contact, Location, Education, Employment      │
│  - Projects, Skills, Achievements, Work Auth, Preferences  │
│  Source: config/profile.json (master)                       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  EVIDENCE REPOSITORY (Atomic, Verifiable)                  │
│  - EvidenceRecord per entity (employment, project, skill)  │
│  - Claims with verification_level, source, approval_status │
│  - Metrics, technologies, contributions, outcomes          │
│  Source: Built from CandidateProfile via create_evidence_repository() │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  APPROVED ANSWER MEMORY (Context-Aware, Versioned)         │
│  - ApprovedAnswer per canonical_question_id                │
│  - Evidence linkage, job_family/seniority context          │
│  - Versioning, approval trail, expiration                  │
│  Source: data/approved_answers.jsonl (persisted)           │
└─────────────────────────────────────────────────────────────┘
```

---

## Evidence Record Standards

### Required Fields for Every EvidenceRecord

| Field | Requirement | Notes |
|-------|-------------|-------|
| `evidence_id` | MANDATORY | Stable UUID: `ev_emp_ecera_sde`, `ev_proj_causal_ai` |
| `entity_type` | MANDATORY | EMPLOYMENT, PROJECT, EDUCATION, SKILL, ACHIEVEMENT, CERTIFICATION, WORK_AUTHORIZATION, PREFERENCE |
| `entity_name` | MANDATORY | Human-readable: "Ecera Systems — Software Developer" |
| `domain` | MANDATORY | "backend", "ai_ml", "full_stack", "education", etc. |
| `experience_type` | MANDATORY | FULL_TIME, INTERNSHIP, FREELANCE, ACADEMIC, PERSONAL_PROJECT, etc. |
| `start_date` / `end_date` | REQUIRED if known | date_precision: "day", "month", "year", "unknown" |
| `claims` | MANDATORY | At least 1 EvidenceClaim per record |
| `technologies` | RECOMMENDED | List of tech stacks |
| `verification_level` | MANDATORY | VERIFIED, CV_SUPPORTED, SELF_REPORTED, UNVERIFIED, CONFLICT, UNKNOWN |
| `source` | MANDATORY | profile_json, cv_parse, github, user_input, llm_inferred, derived |
| `approval_status` | MANDATORY | approved, pending, rejected, needs_review |
| `source_reference` | REQUIRED for VERIFIED/CV_SUPPORTED | "cv §2", "github.com/user/repo", "offer_letter_2026" |

### EvidenceClaim Standards

| Field | Requirement |
|-------|-------------|
| `claim_id` | MANDATORY — stable ID |
| `claim_text` | MANDATORY — atomic factual statement |
| `claim_type` | MANDATORY — "responsibility", "achievement", "technology_used", "metric", "contribution" |
| `verification_level` | MANDATORY — matches record or more specific |
| `verification_source` | REQUIRED for VERIFIED/CV_SUPPORTED |
| `contribution_type` | MANDATORY for projects/employment — SOLE_OWNER, PRIMARY_CONTRIBUTOR, etc. |
| `is_individual` | BOOLEAN — true if solely owned |

---

## Current Evidence Repository State (Baseline)

### Repository Statistics
- **Total Evidence Records:** 38
- **Verified (VERIFIED):** 0
- **CV Supported (CV_SUPPORTED):** 7 (education + 3 employments + 1 project)
- **Self-Reported:** 27 (all skills)
- **Unverified:** 4 (achievements)

### By Entity Type
| Type | Count | Verification Status | Issues |
|------|-------|---------------------|--------|
| EMPLOYMENT | 3 | 3 CV_SUPPORTED | No VERIFIED (no offer letters, contracts) |
| PROJECT | 3 | 1 CV_SUPPORTED, 2 SELF_REPORTED | Causal AI, Brom lack external verification |
| SKILL | 27 | ALL SELF_REPORTED | No evidence linkage to employment/projects |
| ACHIEVEMENT | 4 | ALL SELF_REPORTED | No third-party verification |
| EDUCATION | 1 | CV_SUPPORTED | Only highest degree |

### Critical Gaps

| Gap | Impact | Remediation |
|-----|--------|-------------|
| **0 VERIFIED records** | All answers rely on SELF_REPORTED or CV_SUPPORTED | Collect offer letters, contracts, certifications |
| **Skills unlinked to evidence** | Cannot evidence "2 years Python" claim | Link each skill to specific employment/project |
| **No third-party verification** | Achievements, certifications unverified | Add verification URLs, issuer confirmation |
| **Metrics unverified** | "2000+ users", "5 deployments" unconfirmed | Add analytics screenshots, deployment URLs |
| **Date precision unknown** | Some dates only "month/year" | Specify date_precision per record |

---

## Verification Level Definitions

| Level | Definition | Required Evidence | Example |
|-------|------------|-------------------|---------|
| **VERIFIED** | Independently confirmed by third party | Offer letter, contract, certification, public deployment URL, GitHub commits | "Employed at Ecera Systems Jul 2026–Present" (offer letter) |
| **CV_SUPPORTED** | Stated in candidate's resume/CV | Resume PDF, LinkedIn profile | "Built LMS serving real users" (from CV) |
| **SELF_REPORTED** | Candidate claim without external proof | User input, profile.json | "3 years C++ experience" (from profile) |
| **UNVERIFIED** | No verification attempted | — | "Familiar with Kubernetes" (listed but no project) |
| **CONFLICT** | Multiple sources disagree | Multiple conflicting sources | CGPA: 7.46 (profile) vs 7.71 (external) |
| **UNKNOWN** | Status not assessed | — | Legacy records |

---

## Evidence Retrieval Policy

### Retrieval Priority Order
1. **VERIFIED** evidence (highest trust)
2. **CV_SUPPORTED** evidence (resume-backed)
3. **SELF_REPORTED** with high relevance score
4. **UNVERIFIED** only if no alternative

### Job-Context Filtering
- Required skills → boost evidence with matching technologies
- Job family → boost evidence with matching domain
- Seniority → boost senior-level experience
- Location → filter by work authorization evidence

### Missing Evidence Handling
| Reason | Action |
|--------|--------|
| NOT_IN_PROFILE | ASK_CANDIDATE — escalate to human_review |
| DATE_UNKNOWN | ESTIMATE with explicit uncertainty |
| UNVERIFIED | USE_DEFAULT if low-risk, else ASK_CANDIDATE |
| CONFLICTING | ASK_CANDIDATE — never auto-resolve |

---

## Approved Answer Memory Governance

### Promotion Rules (STRICT)

An answer becomes APPROVED **only when ALL** conditions met:

| Condition | Check |
|-----------|-------|
| ✅ Evidence-supported | All claims traceable to VERIFIED or CV_SUPPORTED evidence |
| ✅ Semantically correct | Meaning matches question intent |
| ✅ Explicitly approved | Human approved OR trusted policy (e.g., DIRECT_RETRIEVAL for email) |
| ✅ Context recorded | job_family, seniority, country, company recorded |
| ✅ Version tracked | Incremental version, supersedes previous |

### Forbidden Promotions
- ❌ LLM-generated answer → auto-approved
- ❌ Template-generated answer → auto-approved
- ❌ High confidence score → auto-approved
- ❌ Repeated use → auto-approved
- ❌ Company-specific answer → global reuse

### Context Matching
```python
# Approved answer reuse requires:
answer.matches_context(
    job_family="backend_engineering",    # Must match
    seniority="mid",                     # Must match
    country="USA",                       # Must match for work_auth
    company="TechCorp"                   # Optional: company-specific
)
```

---

## Evidence Migration & Audit Trail

### Migration Requirements
1. **Idempotent** — Re-running produces same result
2. **Backed up** — Original data preserved before migration
3. **Audited** — Every change logged: field, old_value, new_value, reason, CLAR-ID
4. **Non-destructive** — Conflicts preserved, not silently resolved

### Migration Log Format
```json
{
  "migration_id": "MIG-20261103-001",
  "timestamp": "2026-11-03T10:00:00Z",
  "operation": "work_authorization_restructure",
  "records_affected": 7,
  "changes": [
    {
      "entity_id": "work_auth_usa",
      "field": "authorization_status",
      "old_value": "UNKNOWN",
      "new_value": "REQUIRES_SPONSORSHIP",
      "reason": "Profile.json work_authorization array added",
      "clar_id": "CLAR-0006"
    }
  ]
}
```

---

## Compliance Checklist for Answer Generation

Before any answer is marked READY:

- [ ] All factual claims traceable to evidence IDs
- [ ] Evidence verification_level ≥ CV_SUPPORTED for legal facts
- [ ] No SELF_REPORTED claims for work authorization, salary, dates
- [ ] Country-specific context validated (no global "work_authorized=true")
- [ ] No invented metrics (user counts, performance numbers)
- [ ] No invented companies, roles, dates, technologies
- [ ] Options validated against available choices
- [ ] Length within limits
- [ ] Cross-answer consistency checked (location, sponsorship, auth)

---

## Open Evidence Governance Issues

| Issue | Severity | Blocking |
|-------|----------|----------|
| 0 VERIFIED evidence records | CRITICAL | All legal/high-risk answers |
| Skills lack evidence linkage | HIGH | Technical experience answers |
| Freelance end date uncertain | MEDIUM | Experience calculation |
| Internship vs full-time classification | HIGH | Experience calculation, resume |
| Portfolio URL conflict | MEDIUM | Contact info answers |
| Salary null vs 0 placeholder | MEDIUM | Compensation answers |

---

## Next Steps

1. **Collect VERIFIED evidence** — Offer letters, contracts, certifications, deployment URLs
2. **Link skills to evidence** — Map each skill to specific employment/project
3. **Resolve CLAR-XXXX items** — Update evidence with authoritative values
4. **Add verification_urls** — For achievements, certifications, deployments
5. **Implement evidence freshness** — Auto-flag evidence older than 12 months
6. **Build evidence dashboard** — Visualize coverage by category, verification, job context
