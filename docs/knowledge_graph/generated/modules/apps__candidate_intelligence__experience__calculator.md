---
kind: source-module
source_path: apps/candidate_intelligence/experience/calculator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 055e26c3c0f9783480d0fd6c289f25b7eb6dff29c8e8c2ab700fca90a0f431a1
---

# apps/candidate_intelligence/experience/calculator.py

> Candidate Intelligence — Experience Calculation Engine. Deterministic experience calculations with proper handling of overlapping periods, experience type distinctions, and skill-specific experience tracking.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/experience/calculator.py` (sha256 `055e26c3c0f97834…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/experience/calculator.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20859 bytes |
| Source sha256 | `055e26c3c0f9783480d0fd6c289f25b7eb6dff29c8e8c2ab700fca90a0f431a1` |

## Entry points

- `parse_date` (public_function, line 26)
- `months_between` (public_function, line 44)
- `get_date_range` (public_function, line 49)
- `OverlapPeriod` (public_class, line 61) — via `dataclass`
- `find_overlaps` (public_function, line 75)
- `resolve_overlaps` (public_function, line 107)
- `calculate_experience` (public_function, line 143)
- `calculate_skill_experience` (public_function, line 245)
- `detect_career_gaps` (public_function, line 345)
- `calculate_confidence` (public_function, line 377)
- `generate_calculation_details` (public_function, line 400)
- `calculate_skill_experience_years` (public_function, line 457)
- `format_experience_for_answer` (public_function, line 514)

## Classes

- `OverlapPeriod` (line 61) — Represents an overlapping period between employments.
  - methods: `__str__`

## Functions

- `parse_date(date_value: Any)` (line 26) — Parse various date formats to date object.
- `months_between(start: date, end: date)` (line 44) — Calculate months between two dates (inclusive of start month).
- `get_date_range(emp: EmploymentRecord)` (line 49) — Get effective start/end dates for an employment record.
- `find_overlaps(employments: list[EmploymentRecord])` (line 75) — Detect all overlapping periods between employment records.
- `resolve_overlaps(overlaps: list[OverlapPeriod])` (line 107) — Resolve overlapping months by priority. Priority: FULL_TIME > CONTRACT > PART_TIME > INTERNSHIP > FREELANCE > ACADEMIC > PERSONAL_PROJECT Returns dict of employment_id -> months_to_deduct
- `calculate_experience(profile: CandidateProfile)` (line 143) — Calculate comprehensive experience breakdown from profile. Handles: - Overlapping employment periods - Different experience types (full-time, internship, freelance, etc.) - Skill-specific experience…
- `calculate_skill_experience(profile: CandidateProfile, adjusted_emp_months: dict[str, int])` (line 245) — Calculate skill-specific experience from employment and projects.
- `detect_career_gaps(profile: CandidateProfile)` (line 345) — Detect unexplained gaps in employment timeline.
- `calculate_confidence(profile: CandidateProfile, calc: ExperienceCalculation)` (line 377) — Calculate confidence score for the experience calculation.
- `generate_calculation_details(calc: ExperienceCalculation, overlaps: list, deductions: dict)` (line 400) — Generate human-readable calculation explanation.
- `calculate_skill_experience_years(profile: CandidateProfile, skill_name: str, include_project: bool=True, include_academic: bool=False)` (line 457) — Calculate experience for a specific skill with clear breakdown. Args: profile: Candidate profile skill_name: Skill to calculate (e.g., "Python", "React") include_project: Include project/freelance ex…
- `format_experience_for_answer(profile: CandidateProfile, style: Literal['short', 'detailed', 'bullet']='detailed', include_breakdown: bool=False)` (line 514) — Format experience calculation for use in generated answers.

## Imports (first-party)

- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

