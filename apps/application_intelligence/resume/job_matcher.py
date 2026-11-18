"""Application Intelligence — Job-Resume Matcher.

Analyzes job requirements against master resume to guide tailoring decisions.
"""

from __future__ import annotations

from apps.application_intelligence.context.schemas import JobContext, SkillRequirement
from apps.application_intelligence.resume.schemas import MasterResume, JobResumeMatch, ResumeSection
from apps.candidate_intelligence.profile.schemas import CandidateProfile, EmploymentRecord, ExperienceType


class JobResumeMatcher:
    """Matches job requirements to resume content for tailoring."""

    def __init__(self, profile: CandidateProfile):
        self.profile = profile

    def analyze_match(self, master_resume: MasterResume, job_context: JobContext) -> JobResumeMatch:
        """Analyze how well resume matches job requirements."""

        match = JobResumeMatch(
            job_id=job_context.job_id,
            resume_id=master_resume.resume_id,
        )

        # 1. Skill matching
        match.required_skills_covered, match.required_skills_missing = self._match_skills(
            job_context.technical.required_skills(),
            master_resume.skills,
        )
        match.preferred_skills_covered, match.preferred_skills_missing = self._match_skills(
            job_context.technical.preferred_skills(),
            master_resume.skills,
        )

        # 2. Experience relevance
        match.relevant_employment = self._find_relevant_employment(job_context)
        match.relevant_projects = self._find_relevant_projects(job_context)

        # 3. Gap analysis
        match.experience_gaps = self._identify_experience_gaps(job_context)
        match.skill_gaps = match.required_skills_missing + match.preferred_skills_missing[:3]

        # 4. Tailoring recommendations
        match.recommended_section_order = self._recommend_section_order(job_context)
        match.sections_to_emphasize = self._recommend_emphasis(job_context, match)
        match.sections_to_deemphasize = self._recommend_deemphasis(job_context, match)
        match.bullets_to_rewrite = self._identify_bullets_to_rewrite(job_context, master_resume, match)

        # 5. Overall match score
        match.match_score = self._calculate_match_score(match)

        return match

    def _match_skills(self, job_skills: list[SkillRequirement], resume_skills: list[str]) -> tuple[list[str], list[str]]:
        """Match job skills against resume skills."""
        resume_skills_lower = {s.lower(): s for s in resume_skills}
        covered = []
        missing = []

        for skill_req in job_skills:
            skill_name = skill_req.name
            skill_lower = skill_name.lower()

            # Exact match
            if skill_lower in resume_skills_lower:
                covered.append(skill_name)
            else:
                # Fuzzy match
                matched = False
                for resume_skill, original in resume_skills_lower.items():
                    if self._skills_match(skill_lower, resume_skill):
                        covered.append(skill_name)
                        matched = True
                        break
                if not matched:
                    missing.append(skill_name)

        return covered, missing

    def _skills_match(self, job_skill: str, resume_skill: str) -> bool:
        """Fuzzy skill matching."""
        # Common aliases
        aliases = {
            "javascript": ["js", "javascript", "ecmascript"],
            "typescript": ["ts", "typescript"],
            "react": ["react", "reactjs", "react.js"],
            "next.js": ["nextjs", "next.js", "next js"],
            "node.js": ["nodejs", "node.js", "node js", "node"],
            "postgresql": ["postgres", "postgresql", "psql"],
            "mongodb": ["mongo", "mongodb"],
            "ci/cd": ["cicd", "ci/cd", "ci cd", "continuous integration"],
            "aws": ["aws", "amazon web services"],
            "gcp": ["gcp", "google cloud", "google cloud platform"],
            "kubernetes": ["k8s", "kubernetes"],
            "machine learning": ["ml", "machine learning"],
            "artificial intelligence": ["ai", "artificial intelligence"],
        }

        job_aliases = aliases.get(job_skill, [job_skill])
        resume_aliases = aliases.get(resume_skill, [resume_skill])

        return bool(set(job_aliases) & set(resume_aliases))

    def _find_relevant_employment(self, job_context: JobContext) -> list[dict]:
        """Find employment records relevant to job."""
        relevant = []

        required_skills = [s.name.lower() for s in job_context.technical.required_skills()]
        job_domains = [job_context.job_family.value] if job_context.job_family else []
        if job_context.classification:
            job_domains.append(job_context.classification.domain)

        for emp in self.profile.employment:
            relevance_score = 0
            reasons = []

            # Technology overlap
            emp_techs = [t.lower() for t in emp.technologies]
            tech_overlap = set(emp_techs) & set(required_skills)
            if tech_overlap:
                relevance_score += len(tech_overlap) * 2
                reasons.append(f"Tech overlap: {', '.join(tech_overlap)}")

            # Domain match (infer from experience_type and technologies)
            emp_domain = self._infer_domain(emp)
            if emp_domain and any(d in emp_domain for d in job_domains):
                relevance_score += 3
                reasons.append(f"Domain match: {emp_domain}")

            # Seniority match
            if job_context.seniority and job_context.seniority.value in ["senior", "staff", "lead", "principal"]:
                if emp.experience_type.value in ["full_time", "contract"] and emp.duration_months and emp.duration_months >= 24:
                    relevance_score += 2
                    reasons.append("Senior-level experience")

            if relevance_score > 0:
                relevant.append({
                    "experience_id": emp.experience_id,
                    "company": emp.company,
                    "role": emp.role,
                    "relevance_score": relevance_score,
                    "reasons": reasons,
                    "technologies": emp.technologies,
                    "duration_months": emp.duration_months,
                })

        # Sort by relevance
        relevant.sort(key=lambda x: x["relevance_score"], reverse=True)
        return relevant[:5]  # Top 5

    def _find_relevant_projects(self, job_context: JobContext) -> list[dict]:
        """Find projects relevant to job."""
        relevant = []

        required_skills = [s.name.lower() for s in job_context.technical.required_skills()]
        job_domains = [job_context.job_family.value] if job_context.job_family else []
        if job_context.classification:
            job_domains.append(job_context.classification.domain)

        for proj in self.profile.projects:
            relevance_score = 0
            reasons = []

            # Technology overlap
            proj_techs = [t.lower() for t in proj.technologies]
            tech_overlap = set(proj_techs) & set(required_skills)
            if tech_overlap:
                relevance_score += len(tech_overlap) * 2
                reasons.append(f"Tech overlap: {', '.join(tech_overlap)}")

            # Domain match
            if proj.domain and any(d in proj.domain for d in job_domains):
                relevance_score += 3
                reasons.append(f"Domain match: {proj.domain}")

            # Contribution type (solo/primary better for showcasing)
            if proj.team_size == 1:
                relevance_score += 2
                reasons.append("Solo project")
            elif proj.team_size and proj.team_size <= 3:
                relevance_score += 1
                reasons.append("Small team")

            if relevance_score > 0:
                relevant.append({
                    "project_id": proj.project_id,
                    "name": proj.name,
                    "relevance_score": relevance_score,
                    "reasons": reasons,
                    "technologies": proj.technologies,
                    "team_size": proj.team_size,
                    "outcomes": proj.outcomes,
                })

        relevant.sort(key=lambda x: x["relevance_score"], reverse=True)
        return relevant[:5]

    def _infer_domain(self, emp: EmploymentRecord) -> str:
        """Infer domain from experience type and technologies."""
        # Map experience type to domain
        type_domain_map = {
            ExperienceType.FULL_TIME: "professional",
            ExperienceType.CONTRACT: "professional",
            ExperienceType.INTERNSHIP: "professional",
            ExperienceType.FREELANCE: "freelance",
            ExperienceType.ACADEMIC: "academic",
            ExperienceType.PERSONAL_PROJECT: "personal_project",
        }

        # Check technologies for domain hints
        techs = {t.lower() for t in emp.technologies}

        if "python" in techs and ("django" in techs or "fastapi" in techs or "flask" in techs):
            return "backend"
        if "react" in techs or "typescript" in techs or "javascript" in techs:
            return "frontend"
        if "python" in techs and ("langchain" in techs or "rag" in techs or "llm" in techs):
            return "ai_ml"
        if "docker" in techs or "kubernetes" in techs or "aws" in techs:
            return "devops"

        return type_domain_map.get(emp.experience_type, "professional")

    def _identify_experience_gaps(self, job_context: JobContext) -> list[str]:
        """Identify experience gaps relative to job requirements."""
        gaps = []

        # Years experience gap
        if job_context.experience.minimum_years:
            profile_years = self.profile.get_total_professional_experience_months() / 12
            if profile_years < job_context.experience.minimum_years:
                gaps.append(f"Years experience: {profile_years:.1f}y vs required {job_context.experience.minimum_years}y")

        # Domain experience gap
        if job_context.experience.domain_experience:
            has_domain = any(
                job_context.experience.domain_experience.lower() in emp.domain
                for emp in self.profile.employment
            )
            if not has_domain:
                gaps.append(f"Domain experience: {job_context.experience.domain_experience}")

        # Leadership gap
        if job_context.experience.leadership_requirements:
            has_leadership = any(
                "lead" in emp.role.lower() or "manager" in emp.role.lower()
                for emp in self.profile.employment
            )
            if not has_leadership:
                gaps.append("Leadership experience")

        return gaps

    def _recommend_section_order(self, job_context: JobContext) -> list[ResumeSection]:
        """Recommend section order based on job type."""

        # Default order
        base_order = [
            ResumeSection.HEADER,
            ResumeSection.SUMMARY,
            ResumeSection.EXPERIENCE,
            ResumeSection.PROJECTS,
            ResumeSection.SKILLS,
            ResumeSection.EDUCATION,
            ResumeSection.ACHIEVEMENTS,
        ]

        # Adjust for job family
        if job_context.job_family in ["ai_engineering", "ml_engineering", "data_science"]:
            # Projects more important for AI/ML
            return [
                ResumeSection.HEADER,
                ResumeSection.SUMMARY,
                ResumeSection.PROJECTS,
                ResumeSection.EXPERIENCE,
                ResumeSection.SKILLS,
                ResumeSection.EDUCATION,
                ResumeSection.ACHIEVEMENTS,
            ]
        elif job_context.job_family in ["frontend_engineering", "full_stack_engineering"]:
            # Projects important for frontend/fullstack
            return [
                ResumeSection.HEADER,
                ResumeSection.SUMMARY,
                ResumeSection.EXPERIENCE,
                ResumeSection.PROJECTS,
                ResumeSection.SKILLS,
                ResumeSection.EDUCATION,
            ]
        elif job_context.seniority and job_context.seniority.value in ["senior", "staff", "lead", "principal", "manager", "director"]:
            # Experience first for senior
            return base_order

        return base_order

    def _recommend_emphasis(self, job_context: JobContext, match: JobResumeMatch) -> list[ResumeSection]:
        """Recommend sections to emphasize."""
        emphasize = []

        if match.required_skills_covered:
            emphasize.append(ResumeSection.SKILLS)
        if match.relevant_projects:
            emphasize.append(ResumeSection.PROJECTS)
        if match.relevant_employment:
            emphasize.append(ResumeSection.EXPERIENCE)

        return emphasize

    def _recommend_deemphasis(self, job_context: JobContext, match: JobResumeMatch) -> list[ResumeSection]:
        """Recommend sections to de-emphasize."""
        deemphasize = []

        # Education less important for senior roles
        if job_context.seniority and job_context.seniority.value in ["senior", "staff", "lead", "principal"]:
            deemphasize.append(ResumeSection.EDUCATION)

        # Achievements if not many relevant
        if not match.relevant_projects and not match.relevant_employment:
            deemphasize.append(ResumeSection.ACHIEVEMENTS)

        return deemphasize

    def _identify_bullets_to_rewrite(self, job_context: JobContext, master_resume: MasterResume, match: JobResumeMatch) -> list[dict]:
        """Identify specific bullets that should be rewritten for relevance."""
        bullets_to_rewrite = []

        required_skills = {s.name.lower() for s in job_context.technical.required_skills()}

        for emp in master_resume.employment:
            for i, bullet in enumerate(emp.get("bullets", [])):
                bullet_lower = bullet.lower()
                skill_mentions = [s for s in required_skills if s in bullet_lower]

                if not skill_mentions:
                    # Bullet doesn't mention required skills - candidate for rewrite
                    bullets_to_rewrite.append({
                        "employment_id": emp.get("company", "") + "_" + emp.get("role", ""),
                        "bullet_index": i,
                        "original_bullet": bullet,
                        "reason": "No required skills mentioned",
                        "suggested_skills": list(required_skills)[:3],
                    })

        return bullets_to_rewrite[:10]  # Limit

    def _calculate_match_score(self, match: JobResumeMatch) -> float:
        """Calculate overall match score 0-1."""
        score = 0.0

        # Skills coverage (40%)
        total_required = len(match.required_skills_covered) + len(match.required_skills_missing)
        if total_required > 0:
            score += 0.4 * (len(match.required_skills_covered) / total_required)

        # Preferred skills (20%)
        total_preferred = len(match.preferred_skills_covered) + len(match.preferred_skills_missing)
        if total_preferred > 0:
            score += 0.2 * (len(match.preferred_skills_covered) / total_preferred)

        # Relevant experience (20%)
        if match.relevant_employment:
            score += 0.2 * min(1.0, len(match.relevant_employment) / 3)

        # Relevant projects (10%)
        if match.relevant_projects:
            score += 0.1 * min(1.0, len(match.relevant_projects) / 3)

        # Gap penalty (10%)
        gap_penalty = min(0.1, len(match.experience_gaps) * 0.02 + len(match.skill_gaps) * 0.01)
        score -= gap_penalty

        return max(0.0, min(1.0, score))
