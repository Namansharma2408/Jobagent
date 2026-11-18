# Candidate Data Quality Report — Phase 2A

**Date:** 2026-11-03
**Assessment:** Baseline quality after migration fixes

---

## Executive Summary

| Dimension | Score | Status |
|-----------|-------|--------|
| **Completeness** | 78% | Partial |
| **Consistency** | 65% | Issues |
| **Accuracy** | 72% | Unverified |
| **Provenance** | 90% | Good |
| **Security** | 100% | Fixed |
| **Usability** | 85% | Good |

**Overall:** **73/100** — Functional but requires CLAR resolution for production use.

---

## Detailed Quality Assessment

### 1. Completeness (78%)

| Section | Fields Required | Fields Present | Coverage | Gaps |
|---------|-----------------|----------------|----------|------|
| Identity | 6 | 6 | 100% | — |
| Contact | 8 | 7 | 88% | portfolio URL conflict |
| Location | 14 | 12 | 86% | current_address_full vs permanent, ZIP codes |
| Education | 15 | 14 | 93% | CGPA conflict, graduation date precision |
| Employment | 12 | 11 | 92% | Freelance end date, classification |
| Projects | 12 | 11 | 92% | GitHub URLs missing |
| Skills | 8 | 27 skills | 100% | All UNVERIFIED, no evidence linkage |
| Achievements | 7 | 4 | 100% | All UNVERIFIED |
| Work Auth | 8 | 7 countries | 88% | Candidate confirmation needed |
| Preferences | 18 | 17 | 94% | Relocation vs onsite clarity |

**Missing Critical Fields:**
- US/International work authorization status (CLAR-0006, CLAR-0007)
- Actual salary/CTC values (CLAR-0008)
- Skill evidence linkage (CLAR-0011)

---

### 2. Consistency (65%)

**Conflicts Identified:**

| Conflict ID | Fields | Sources | Severity |
|-------------|--------|---------|----------|
| CLAR-0001 | CGPA | profile=7.46, facts=7.46, external=7.71 | HIGH |
| CLAR-0002 | Currently employed | profile=true, knowledge="No" | HIGH |
| CLAR-0003 | Portfolio URL | profile="", knowledge=URL | MEDIUM |
| CLAR-0004 | Current address | profile=Bhilai, knowledge.current_address_full=Kurukshetra | HIGH |
| CLAR-0005 | ZIP codes | Two codes, mapping unclear | MEDIUM |
| CLAR-0008 | Salary | 0.0 placeholders | HIGH |
| CLAR-0009 | Freelance end | knowledge="Not doing now", loader=Aug 2026 | MEDIUM |
| CLAR-0010 | Total experience | profile=1yr, calc=0.42yr | HIGH |

---

### 3. Accuracy (72%)

| Data Type | Verified | Self-Reported | Unverified | Notes |
|-----------|----------|---------------|------------|-------|
| Identity | Yes (govt ID) | — | — | — |
| Contact | Yes (email/phone) | — | portfolio | Email verified via use |
| Education | Yes (CV) | CGPA | graduation_date | CV_SUPPORTED |
| Employment | Yes (CV/Offers) | — | — | 3 records CV_SUPPORTED |
| Projects | Partial (GitHub) | 2/3 | metrics | IIT Campus verified |
| Skills | — | 27/27 | — | CRITICAL: 0% verified |
| Achievements | — | 4/4 | — | No third-party verification |
| Work Auth | India Yes | 6 countries | — | CLAR-0006/0007 |
| Salary | — | — | 0.0 placeholders | CRITICAL |

---

### 4. Provenance (90%)

| Source | Provenance Quality | Notes |
|--------|-------------------|-------|
| config/profile.json | Source=profile_json, timestamps | Authoritative |
| config/facts.json | Full provenance per fact | Best practice |
| config/knowledge.json | Source=profile/user, no timestamps on all | Aliases cleaned |
| Evidence Repo | Built from profile, verification_level set | Runtime only |
| Approved Answers | Versioned, approved_by, approved_at | Empty initially |

---

### 5. Security (100% — Fixed)

| Issue | Before | After |
|-------|--------|-------|
| Password in profile.json | Present | Removed |
| Passphrase in knowledge.json | Present | Removed |
| Global work_authorized=true | Present | Country-specific |
| Global sponsorship=false | Present | Country-specific |
| Salary=0.0 placeholders | Present | Null |

---

### 6. Usability (85%)

| Aspect | Score | Notes |
|--------|-------|-------|
| Schema clarity | 90% | Pydantic models with validation |
| Loader robustness | 85% | Handles missing dates, conflicts |
| Retrieval relevance | 80% | Hybrid scoring works |
| Answer strategies | 85% | 6 strategies, clear routing |
| Validation gates | 90% | Multi-layer validation |
| Resume tailoring | 80% | 90% fact preservation |
| Test coverage | 70% | Management command only |

---

## Evidence Repository Quality

### Current State (38 Records)

| Entity Type | Count | Verified | CV_Supported | Self_Reported | Issues |
|-------------|-------|----------|--------------|---------------|--------|
| EMPLOYMENT | 3 | 0 | 3 | 0 | No VERIFIED (no offer letters) |
| PROJECT | 3 | 0 | 1 | 2 | Causal AI, Brom unverified |
| SKILL | 27 | 0 | 0 | 27 | 0% verified, no evidence linkage |
| ACHIEVEMENT | 4 | 0 | 0 | 4 | No third-party verification |
| EDUCATION | 1 | 0 | 1 | 0 | CV_SUPPORTED |

---

## Answer Generation Quality (Test Results)

### Backend Engineer Job (10 Questions)

| Question | Strategy | Validation | Quality Issue |
|----------|----------|------------|---------------|
| Full name | DIRECT_RETRIEVAL | READY | — |
| Email | DIRECT_RETRIEVAL | READY | — |
| Python experience | CALCULATED | READY | Returns 2.0 prof years (incl academic) |
| Total experience | CALCULATED | READY | Returns 0.9yr (should be 1+) |
| Visa sponsorship (US) | HUMAN_REVIEW | INSUFFICIENT | Correctly blocked |
| Work arrangement | TEMPLATE_GENERATION | READY | Template-based |
| Notice period | CALCULATED | READY | Returns 0 |
| Why company | LLM_GENERATION | INSUFFICIENT | LLM not implemented |
| Technical challenge | LLM_GENERATION | INSUFFICIENT | LLM not implemented |
| Cover letter | LLM_GENERATION | INSUFFICIENT | LLM not implemented |

**Summary:** 6/10 READY, 4/10 need human review (3 LLM, 1 legal)

---

## Quality Gates for Production

| Gate | Current | Required | Status |
|------|---------|----------|--------|
| No credentials in configs | PASS | PASS | PASS |
| Work auth country-specific | PASS | PASS | PASS |
| Salary null not zero | PASS | PASS | PASS |
| Knowledge aliases clean | PASS | PASS | PASS |
| Evidence verified >= 50% | 0% | >=50% | FAIL |
| Skills evidence-linked | 0% | 100% | FAIL |
| Experience calc accurate | 0.42 vs 1.0 | +/-0.1yr | FAIL |
| All CLAR resolved | 0/12 | 12/12 | FAIL |
| LLM generation implemented | Stub | Real | FAIL |
| Full test suite passing | Partial | All | FAIL |

---

## Recommended Priority Fixes

### P0 — Blockers
1. Resolve all 12 CLAR items
2. Verify skills with evidence
3. Fix experience calculation
4. Implement Ollama LLM generation
5. Collect VERIFIED evidence

### P1 — High Priority
6. Extend resume verifier
7. Add unit tests
8. Persist evidence repository
9. Add evidence freshness checks

### P2 — Medium Priority
10. Real ATS integration
11. PDF resume parsing
12. Evidence dashboard
