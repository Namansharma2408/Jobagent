"""Application Intelligence — Evidence Selector for Resume.

Selects and prioritizes candidate evidence for resume tailoring.
"""

from __future__ import annotations


from apps.candidate_intelligence.evidence.schemas import EvidenceRecord, EvidenceRepository, EntityType
from apps.application_intelligence.context.schemas import JobContext


class ResumeEvidenceSelector:
    """Selects evidence for resume tailoring based on job requirements."""

    def __init__(self, repository: EvidenceRepository):
        self.repository = repository

    def select_for_job(self, job_context: JobContext) -> dict[str, list[EvidenceRecord]]:
        """Select and prioritize evidence for a specific job."""

        required_skills = [s.name.lower() for s in job_context.technical.required_skills()]
        preferred_skills = [s.name.lower() for s in job_context.technical.preferred_skills()]
        all_job_skills = set(required_skills) | set(preferred_skills)

        job_domains = []
        if job_context.job_family:
            job_domains.append(job_context.job_family.value)
        if job_context.classification and job_context.classification.domain:
            job_domains.append(job_context.classification.domain)

        selected = {
            "employment": [],
            "projects": [],
            "skills": [],
            "education": [],
            "achievements": [],
        }

        # 1. Employment evidence
        for ev in self.repository.get_by_type(EntityType.EMPLOYMENT):
            score = self._score_employment(ev, all_job_skills, job_domains, job_context)
            if score > 0:
                ev._resume_score = score
                selected["employment"].append(ev)

        # 2. Project evidence
        for ev in self.repository.get_by_type(EntityType.PROJECT):
            score = self._score_project(ev, all_job_skills, job_domains, job_context)
            if score > 0:
                ev._resume_score = score
                selected["projects"].append(ev)

        # 3. Skill evidence
        for ev in self.repository.get_by_type(EntityType.SKILL):
            if ev.entity_name.lower() in all_job_skills:
                ev._resume_score = 3.0 if ev.entity_name.lower() in required_skills else 2.0
                selected["skills"].append(ev)

        # 4. Education (usually include highest)
        edu_evidence = self.repository.get_by_type(EntityType.EDUCATION)
        if edu_evidence:
            selected["education"] = sorted(edu_evidence, key=lambda e: e.start_date or "", reverse=True)[:2]

        # 5. Achievements (top relevant)
        for ev in self.repository.get_by_type(EntityType.ACHIEVEMENT):
            score = self._score_achievement(ev, all_job_skills, job_domains)
            if score > 0:
                ev._resume_score = score
                selected["achievements"].append(ev)

        # Sort each category by score
        for category in selected:
            selected[category].sort(key=lambda e: getattr(e, '_resume_score', 0), reverse=True)

        # Limit per category
        selected["employment"] = selected["employment"][:5]
        selected["projects"] = selected["projects"][:5]
        selected["skills"] = selected["skills"][:15]
        selected["achievements"] = selected["achievements"][:5]

        return selected

    def _score_employment(
        self,
        ev: EvidenceRecord,
        job_skills: set[str],
        job_domains: list[str],
        job_context: JobContext,
    ) -> float:
        score = 0.0

        # Technology overlap
        ev_techs = {t.lower() for t in ev.technologies}
        tech_overlap = ev_techs & job_skills
        score += len(tech_overlap) * 2.0

        # Domain match
        if ev.domain and any(d in ev.domain for d in job_domains):
            score += 3.0

        # Recency (current or recent)
        if ev.is_current:
            score += 2.0

        # Verification level
        if ev.verification_level.value == "verified":
            score += 1.0
        elif ev.verification_level.value == "cv_supported":
            score += 0.5

        # Seniority match
        if job_context.seniority and job_context.seniority.value in ["senior", "staff", "lead", "principal"]:
            if ev.experience_type in ["full_time", "contract"]:
                score += 1.0

        return score

    def _score_project(
        self,
        ev: EvidenceRecord,
        job_skills: set[str],
        job_domains: list[str],
        job_context: JobContext,
    ) -> float:
        score = 0.0

        # Technology overlap
        ev_techs = {t.lower() for t in ev.technologies}
        tech_overlap = ev_techs & job_skills
        score += len(tech_overlap) * 2.5  # Projects weighted higher for tech match

        # Domain match
        if ev.domain and any(d in ev.domain for d in job_domains):
            score += 3.0

        # Contribution type
        contribution_boost = {
            "sole_owner": 2.0,
            "primary_contributor": 1.5,
            "significant_contributor": 1.0,
            "contributor": 0.5,
        }
        score += contribution_boost.get(ev.contribution_type.value, 0)

        # Outcomes/metrics
        if ev.metrics:
            score += 1.0

        # Verification
        if ev.approval_status == "approved":
            score += 1.0

        return score

    def _score_achievement(
        self,
        ev: EvidenceRecord,
        job_skills: set[str],
        job_domains: list[str],
    ) -> float:
        score = 0.0

        # Domain relevance
        if ev.domain and any(d in ev.domain for d in job_domains):
            score += 2.0

        # Technical achievements more relevant for tech roles
        if ev.domain in ["technical_achievement", "competition", "award"]:
            score += 1.0

        return score

    def get_evidence_for_section(
        self,
        section: str,
        job_context: JobContext,
        max_items: int = 5,
    ) -> list[EvidenceRecord]:
        """Get prioritized evidence for a specific resume section."""

        selected = self.select_for_job(job_context)

        section_map = {
            "experience": "employment",
            "projects": "projects",
            "skills": "skills",
            "education": "education",
            "achievements": "achievements",
        }

        category = section_map.get(section.lower(), section.lower())
        evidence = selected.get(category, [])

        return evidence[:max_items]
