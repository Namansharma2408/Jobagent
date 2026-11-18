"""Application Intelligence — Resume Tailoring Engine.

Creates job-specific resume variants from master resume using candidate evidence.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import TYPE_CHECKING

from apps.application_intelligence.resume.schemas import (
    TailoredResume,
    MasterResume,
    JobResumeMatch,
    SectionTailoring,
    BulletOptimization,
    ResumeSection,
    TailoringAction,
    ResumeVerificationReport,
)
from apps.application_intelligence.resume.parser import ResumeParser
from apps.application_intelligence.resume.job_matcher import JobResumeMatcher
from apps.application_intelligence.resume.evidence_selector import ResumeEvidenceSelector
# Lazy import to avoid circular dependency with candidate_intelligence orchestrator
# from apps.application_intelligence.resume.intelligence import (
#     ResumeIntelligenceEngine,
#     ResumePlan,
#     TailoredBullet,
# )
from apps.application_intelligence.context.schemas import JobContext, JobAnalysis
from apps.candidate_intelligence.evidence.schemas import EvidenceRepository
from apps.candidate_intelligence.profile.schemas import CandidateProfile

if TYPE_CHECKING:
    from apps.application_intelligence.resume.intelligence import ResumePlan


class ResumeTailor:
    """Creates tailored resume variants for specific jobs."""

    def __init__(
        self,
        profile: CandidateProfile,
        evidence_repo: EvidenceRepository,
        master_resume: MasterResume = None,
    ):
        self.profile = profile
        self.evidence_repo = evidence_repo
        self.master_resume = master_resume
        self.parser = ResumeParser()
        self.matcher = JobResumeMatcher(profile)
        self.evidence_selector = ResumeEvidenceSelector(evidence_repo)

    def load_master_resume(self, resume_path: str = None) -> MasterResume:
        """Load and parse master resume."""
        if self.master_resume:
            return self.master_resume

        if not resume_path:
            resume_path = self.profile.contact.resume_path or "/home/naman/CodeFiles/Jobagent/config/resume.pdf"

        # For now, build from profile data since PDF parsing is complex
        # In production, use pdfplumber or similar
        self.master_resume = self._build_master_from_profile()
        return self.master_resume

    def _build_master_from_profile(self) -> MasterResume:
        """Build MasterResume from CandidateProfile (fallback when PDF parsing unavailable)."""

        sections = {}

        # Header
        sections[ResumeSection.HEADER] = f"{self.profile.identity.full_name}\n{self.profile.contact.email} | {self.profile.contact.phone}\n{self.profile.contact.linkedin} | {self.profile.contact.github}"

        # Summary
        current = self.profile.get_current_employment()
        summary_parts = []
        if current:
            summary_parts.append(f"{current.role} at {current.company}")
        summary_parts.append(f"{self.profile.get_total_professional_experience_months()/12:.1f} years professional experience")
        summary_parts.append("B.Tech CSE, IIT Bhilai (Expected 2027)")
        sections[ResumeSection.SUMMARY] = " | ".join(summary_parts)

        # Experience
        exp_lines = []
        for emp in self.profile.employment:
            exp_lines.append(f"{emp.company} — {emp.role} — {emp.start_date} to {'Present' if emp.is_current else emp.end_date}")
            for resp in emp.responsibilities:
                exp_lines.append(f"• {resp}")
            if emp.achievements:
                for ach in emp.achievements:
                    exp_lines.append(f"• {ach}")
            exp_lines.append("")
        sections[ResumeSection.EXPERIENCE] = "\n".join(exp_lines).strip()

        # Projects
        proj_lines = []
        for proj in self.profile.projects:
            proj_lines.append(proj.name)
            if proj.description:
                proj_lines.append(proj.description)
            if proj.technologies:
                proj_lines.append(f"Tech: {', '.join(proj.technologies)}")
            for outcome in proj.outcomes:
                proj_lines.append(f"• {outcome}")
            proj_lines.append("")
        sections[ResumeSection.PROJECTS] = "\n".join(proj_lines).strip()

        # Education
        edu_lines = []
        for edu in self.profile.education:
            edu_lines.append(f"{edu.institution}")
            edu_lines.append(f"{edu.degree} in {edu.field_of_study}")
            if edu.cgpa:
                edu_lines.append(f"CGPA: {edu.cgpa}/{edu.cgpa_scale}")
            if edu.graduation_year:
                edu_lines.append(f"Expected: {edu.graduation_year}")
            edu_lines.append("")
        sections[ResumeSection.EDUCATION] = "\n".join(edu_lines).strip()

        # Skills
        skill_lines = []
        for skill in self.profile.skills:
            skill_lines.append(skill.name)
        sections[ResumeSection.SKILLS] = ", ".join(skill_lines)

        # Achievements
        ach_lines = []
        for ach in self.profile.achievements:
            ach_lines.append(f"• {ach.title}: {ach.description}")
        sections[ResumeSection.ACHIEVEMENTS] = "\n".join(ach_lines)

        return MasterResume(
            resume_id="master_from_profile",
            full_text="\n\n".join(sections.values()),
            sections=sections,
            employment=[{
                "company": emp.company,
                "role": emp.role,
                "dates": f"{emp.start_date} to {'Present' if emp.is_current else emp.end_date}",
                "bullets": emp.responsibilities + emp.achievements,
                "technologies": emp.technologies,
            } for emp in self.profile.employment],
            projects=[{
                "name": proj.name,
                "description": proj.description,
                "technologies": proj.technologies,
                "bullets": proj.outcomes,
            } for proj in self.profile.projects],
            education=[{
                "institution": edu.institution,
                "degree": edu.degree,
                "field_of_study": edu.field_of_study,
                "graduation_year": edu.graduation_year,
                "cgpa": edu.cgpa,
            } for edu in self.profile.education],
            skills=[s.name for s in self.profile.skills],
            achievements=[ach.title for ach in self.profile.achievements],
        )

    def tailor_for_job(
        self,
        job_context: JobContext,
        master_resume: MasterResume = None,
    ) -> TailoredResume:
        """Create tailored resume for a specific job."""

        if master_resume is None:
            master_resume = self.load_master_resume()

        # 1. Analyze match
        match = self.matcher.analyze_match(master_resume, job_context)

        # 2. Select evidence
        selected_evidence = self.evidence_selector.select_for_job(job_context)

        # 3. Tailor each section
        tailored_sections = {}
        all_evidence_ids = []

        for section in ResumeSection:
            if section not in master_resume.sections:
                continue

            original = master_resume.sections[section]
            tailored = self._tailor_section(
                section=section,
                original_content=original,
                match=match,
                selected_evidence=selected_evidence,
                job_context=job_context,
            )

            tailored_sections[section] = tailored
            all_evidence_ids.extend(tailored.evidence_ids_used)

        # 4. Build full tailored resume
        section_order = match.recommended_section_order or list(ResumeSection)
        full_text_parts = []

        for section in section_order:
            if section in tailored_sections:
                full_text_parts.append(tailored_sections[section].tailored_content)

        full_text = "\n\n".join(full_text_parts)

        # 5. Create tailored resume object
        tailored = TailoredResume(
            resume_id=f"tailored_{job_context.job_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            master_resume_id=master_resume.resume_id,
            job_id=job_context.job_id,
            job_title=job_context.title,
            company_name=job_context.company.name,
            full_text=full_text,
            sections=tailored_sections,
            evidence_ids_used=list(set(all_evidence_ids)),
            job_requirements_matched=match.required_skills_covered + match.preferred_skills_covered,
            job_requirements_missing=match.required_skills_missing + match.preferred_skills_missing,
        )

        # 6. Verify
        verification = self.verify_tailored_resume(tailored, master_resume)
        tailored.ats_compatibility_score = verification.ats_score
        tailored.fact_preservation_score = verification.overall_fact_score
        tailored.relevance_score = match.match_score
        tailored.verification_report = self._format_verification_report(verification)
        tailored.verified_at = datetime.utcnow()

        return tailored

    def _tailor_section(
        self,
        section: ResumeSection,
        original_content: str,
        match: JobResumeMatch,
        selected_evidence: dict[str, list],
        job_context: JobContext,
    ) -> SectionTailoring:
        """Tailor a single resume section."""

        actions = []
        bullet_optimizations = []
        evidence_ids_used = []

        # Determine action for this section
        if section in match.sections_to_emphasize:
            actions.append(TailoringAction.EMPHASIZE)
        elif section in match.sections_to_deemphasize:
            actions.append(TailoringAction.DEEMPHASIZE)
        else:
            actions.append(TailoringAction.KEEP)

        # Section-specific tailoring
        if section == ResumeSection.SUMMARY:
            tailored_content, new_evidence_ids = self._tailor_summary(
                original_content, match, selected_evidence, job_context
            )
            evidence_ids_used.extend(new_evidence_ids)

        elif section == ResumeSection.EXPERIENCE:
            tailored_content, new_evidence_ids, optimizations = self._tailor_experience(
                original_content, match, selected_evidence, job_context
            )
            evidence_ids_used.extend(new_evidence_ids)
            bullet_optimizations.extend(optimizations)

        elif section == ResumeSection.PROJECTS:
            tailored_content, new_evidence_ids, optimizations = self._tailor_projects(
                original_content, match, selected_evidence, job_context
            )
            evidence_ids_used.extend(new_evidence_ids)
            bullet_optimizations.extend(optimizations)

        elif section == ResumeSection.SKILLS:
            tailored_content, new_evidence_ids = self._tailor_skills(
                original_content, match, selected_evidence, job_context
            )
            evidence_ids_used.extend(new_evidence_ids)

        elif section == ResumeSection.EDUCATION:
            tailored_content, new_evidence_ids = self._tailor_education(
                original_content, match, job_context
            )
            evidence_ids_used.extend(new_evidence_ids)

        else:
            tailored_content = original_content

        # Calculate relevance score
        relevance = self._calculate_section_relevance(section, match, tailored_content)

        return SectionTailoring(
            section=section,
            original_content=original_content,
            tailored_content=tailored_content,
            actions=actions,
            bullet_optimizations=bullet_optimizations,
            evidence_ids_used=evidence_ids_used,
            relevance_score=relevance,
        )


    def _tailor_summary(
        self,
        original: str,
        match: JobResumeMatch,
        selected_evidence: dict,
        job_context: JobContext,
    ) -> tuple[str, list[str]]:
        """Create a job-specific summary using verified profile evidence."""

        evidence_ids = []
        parts = []

        # Mention matched skills without exaggerating proficiency.
        top_skills = match.required_skills_covered[:3]
        if top_skills:
            parts.append(
                f"Relevant skills include {', '.join(top_skills)}."
            )

        # Include employment only when the matcher has supporting evidence.
        relevant_employment = match.relevant_employment or []
        if relevant_employment:
            top_emp = relevant_employment[0]

            role = top_emp.get("role", "")
            company = top_emp.get("company", "")
            duration = top_emp.get("duration_months", 0)

            if role and company:
                parts.append(
                    f"Relevant experience: {role} at {company}."
                )

            if duration:
                years, months = divmod(int(duration), 12)
                parts.append(
                    f"Experience duration: {years} years and {months} months."
                )

            experience_id = top_emp.get("experience_id")
            if experience_id:
                evidence_ids.append(f"ev_{experience_id}")

            reasons = top_emp.get("reasons") or []
            if reasons:
                parts.append(
                    f"Relevant strengths: {', '.join(reasons[:2])}."
                )

        # Read education from the supplied candidate profile.
        for edu in self.profile.education:
            degree = getattr(edu, "degree", "")
            field = getattr(edu, "field_of_study", "")
            institution = getattr(edu, "institution", "")
            graduation_year = getattr(edu, "graduation_year", None)

            education_text = " ".join(
                value for value in (degree, field) if value
            )

            if institution:
                education_text += f" at {institution}"

            if graduation_year:
                education_text += f" (Graduation: {graduation_year})"

            if education_text:
                parts.append(education_text + ".")

        if not parts:
            parts.append(
                f"Candidate profile tailored for the "
                f"{job_context.title} opportunity at "
                f"{job_context.company.name}."
            )

        return " ".join(parts), evidence_ids

    def _tailor_experience(
        self,
        original: str,
        match: JobResumeMatch,
        selected_evidence: dict,
        job_context: JobContext,
    ) -> tuple[str, list[str], list[BulletOptimization]]:
        """Tailor experience section - reorder and rewrite bullets."""

        evidence_ids = []
        optimizations = []

        # Parse original into entries
        entries = self._parse_experience_entries(original)

        # Score and reorder entries
        scored_entries = []
        for entry in entries:
            emp_id = f"{entry['company']}_{entry['role']}".replace(" ", "_")
            relevance = 0
            for rel_emp in match.relevant_employment:
                if rel_emp['company'].lower() in entry['company'].lower():
                    relevance = rel_emp['relevance_score']
                    evidence_ids.append(f"ev_{rel_emp['experience_id']}")
                    break
            scored_entries.append((relevance, entry))

        # Sort by relevance
        scored_entries.sort(key=lambda x: x[0], reverse=True)

        # Rewrite bullets for top entries
        tailored_lines = []
        for relevance, entry in scored_entries:
            tailored_lines.append(f"{entry['company']} — {entry['role']} — {entry['dates']}")

            for i, bullet in enumerate(entry['bullets']):
                # Check if bullet mentions required skills
                bullet_lower = bullet.lower()
                skill_mentions = [s for s in match.required_skills_covered if s.lower() in bullet_lower]

                if not skill_mentions and match.required_skills_covered:
                    # Rewrite bullet to include relevant skill
                    optimized = self._optimize_bullet(
                        bullet,
                        match.required_skills_covered[:3],
                        entry['technologies'],
                    )
                    if optimized != bullet:
                        optimizations.append(BulletOptimization(
                            original_bullet=bullet,
                            optimized_bullet=optimized,
                            action=TailoringAction.REWRITE,
                            evidence_ids=[f"ev_{emp_id}"] if (emp_id := entry.get('company')) else [],
                            job_relevance_score=0.8,
                            fact_changes=[f"Added skill context: {', '.join(match.required_skills_covered[:3])}"],
                        ))
                        bullet = optimized

                tailored_lines.append(f"• {bullet}")

            tailored_lines.append("")

        return "\n".join(tailored_lines).strip(), evidence_ids, optimizations

    def _optimize_bullet(self, bullet: str, target_skills: list[str], current_techs: list[str]) -> str:
        """Rewrite bullet to incorporate target skills while preserving facts."""

        # Find a target skill not mentioned but in current techs
        for skill in target_skills:
            if skill.lower() not in bullet.lower() and skill in current_techs:
                # Insert naturally
                if "using" in bullet.lower() or "with" in bullet.lower():
                    return bullet
                return f"{bullet.rstrip('.')} using {skill}."

        return bullet

    def _parse_experience_entries(self, text: str) -> list[dict]:
        """Parse experience text into structured entries."""
        entries = []
        lines = text.split('\n')

        current = {}
        for line in lines:
            line = line.strip()
            if not line:
                if current:
                    entries.append(current)
                    current = {}
                continue

            if line.startswith(('•', '-', '*')):
                bullet = line[1:].strip()
                current.setdefault('bullets', []).append(bullet)
            elif '—' in line or '|' in line:
                if current:
                    entries.append(current)
                parts = [p.strip() for p in line.replace('|', '—').split('—')]
                current = {
                    'company': parts[0] if len(parts) > 0 else '',
                    'role': parts[1] if len(parts) > 1 else '',
                    'dates': parts[2] if len(parts) > 2 else '',
                    'bullets': [],
                    'technologies': [],
                }

        if current:
            entries.append(current)

        return entries

    def _tailor_projects(
        self,
        original: str,
        match: JobResumeMatch,
        selected_evidence: dict,
        job_context: JobContext,
    ) -> tuple[str, list[str], list[BulletOptimization]]:
        """Tailor projects section - prioritize relevant projects."""

        evidence_ids = []
        optimizations = []

        # Parse projects
        projects = self._parse_project_entries(original)

        # Score and reorder
        scored = []
        for proj in projects:
            relevance = 0
            for rel_proj in match.relevant_projects:
                if rel_proj['name'].lower() in proj['name'].lower():
                    relevance = rel_proj['relevance_score']
                    evidence_ids.append(f"ev_{rel_proj['project_id']}")
                    break
            scored.append((relevance, proj))

        scored.sort(key=lambda x: x[0], reverse=True)

        # Build tailored output
        tailored_lines = []
        for relevance, proj in scored[:4]:  # Top 4 projects
            tailored_lines.append(proj['name'])
            if proj['description']:
                tailored_lines.append(proj['description'])
            if proj['technologies']:
                tailored_lines.append(f"Technologies: {', '.join(proj['technologies'])}")
            for bullet in proj['bullets']:
                tailored_lines.append(f"• {bullet}")
            tailored_lines.append("")

        return "\n".join(tailored_lines).strip(), evidence_ids, optimizations

    def _parse_project_entries(self, text: str) -> list[dict]:
        """Parse project text into structured entries."""
        projects = []
        entries = text.split('\n\n')

        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue

            lines = [l.strip() for l in entry.split('\n') if l.strip()]
            if not lines:
                continue

            proj = {
                'name': lines[0],
                'description': '',
                'technologies': [],
                'bullets': [],
            }

            for line in lines[1:]:
                if line.lower().startswith(('tech:', 'technologies:', 'stack:')):
                    tech_text = re.sub(r'^(?:tech|technologies|stack):\s*', '', line, flags=re.IGNORECASE)
                    proj['technologies'] = [t.strip() for t in re.split(r'[,\|;]', tech_text)]
                elif line.startswith(('•', '-', '*')):
                    proj['bullets'].append(line[1:].strip())
                else:
                    proj['description'] += line + " "

            projects.append(proj)

        return projects

    def _tailor_skills(
        self,
        original: str,
        match: JobResumeMatch,
        selected_evidence: dict,
        job_context: JobContext,
    ) -> tuple[str, list[str]]:
        """Tailor skills section - prioritize required skills."""

        evidence_ids = []

        # Extract original skills
        original_skills = [s.strip() for s in re.split(r'[,\|;]', original) if s.strip()]

        # Prioritize: required > preferred > others
        prioritized = []

        # Required skills first
        for skill in match.required_skills_covered:
            if skill not in prioritized:
                prioritized.append(skill)
                evidence_ids.append(f"ev_skill_{skill.lower().replace(' ', '_')}")

        # Preferred skills
        for skill in match.preferred_skills_covered:
            if skill not in prioritized:
                prioritized.append(skill)

        # Original skills not already included
        for skill in original_skills:
            if skill.lower() not in [s.lower() for s in prioritized]:
                prioritized.append(skill)

        return ", ".join(prioritized[:20]), evidence_ids  # Limit to 20

    def _tailor_education(
        self,
        original: str,
        match: JobResumeMatch,
        job_context: JobContext,
    ) -> tuple[str, list[str]]:
        """Tailor education - usually keep as-is, maybe reorder."""
        return original, []

    def _calculate_section_relevance(
        self,
        section: ResumeSection,
        match: JobResumeMatch,
        tailored_content: str,
    ) -> float:
        """Calculate relevance score for tailored section."""

        if section == ResumeSection.EXPERIENCE and match.relevant_employment:
            return min(1.0, len(match.relevant_employment) / 3)
        elif section == ResumeSection.PROJECTS and match.relevant_projects:
            return min(1.0, len(match.relevant_projects) / 3)
        elif section == ResumeSection.SKILLS and match.required_skills_covered:
            total = len(match.required_skills_covered) + len(match.required_skills_missing)
            return len(match.required_skills_covered) / total if total > 0 else 0.5
        return 0.5

    # ============================================================
    # Verification
    # ============================================================

    def verify_tailored_resume(
        self,
        tailored: TailoredResume,
        master: MasterResume,
    ) -> ResumeVerificationReport:
        """Verify tailored resume preserves facts."""

        report = ResumeVerificationReport(
            resume_id=tailored.resume_id,
            master_resume_id=master.resume_id,
            job_id=tailored.job_id,
        )

        # Extract entities from both
        master_companies = {e['company'].lower() for e in master.employment}
        tailored_companies = self._extract_companies(tailored.full_text)

        report.invented_companies = list(tailored_companies - master_companies)
        report.companies_verified = len(report.invented_companies) == 0

        # Check roles
        master_roles = {e['role'].lower() for e in master.employment}
        tailored_roles = self._extract_roles(tailored.full_text)
        report.invented_roles = list(tailored_roles - master_roles)
        report.roles_verified = len(report.invented_roles) == 0

        # Check technologies
        master_techs = set()
        for e in master.employment:
            master_techs.update(t.lower() for t in e.get('technologies', []))
        for p in master.projects:
            master_techs.update(t.lower() for t in p.get('technologies', []))

        tailored_techs = self._extract_technologies(tailored.full_text)
        report.invented_technologies = list(tailored_techs - master_techs)
        report.technologies_verified = len(report.invented_technologies) == 0

        # Overall scores
        issues = []
        if report.invented_companies:
            issues.append(f"Invented companies: {report.invented_companies}")
        if report.invented_roles:
            issues.append(f"Invented roles: {report.invented_roles}")
        if report.invented_technologies:
            issues.append(f"Invented technologies: {report.invented_technologies[:10]}")

        report.issues = issues
        report.overall_fact_score = 1.0 - (len(issues) * 0.1)
        report.ats_score = self._calculate_ats_score(tailored.full_text)
        report.passed = report.overall_fact_score >= 0.8 and report.ats_score >= 0.7

        return report

    def _extract_companies(self, text: str) -> set[str]:
        """Extract company names from resume text."""
        # Simple heuristic: lines with "—" pattern
        companies = set()
        for line in text.split('\n'):
            if '—' in line:
                parts = line.split('—')
                if parts:
                    companies.add(parts[0].strip().lower())
        return companies

    def _extract_roles(self, text: str) -> set[str]:
        """Extract role titles from resume text."""
        roles = set()
        for line in text.split('\n'):
            if '—' in line:
                parts = line.split('—')
                if len(parts) > 1:
                    roles.add(parts[1].strip().lower())
        return roles

    def _extract_technologies(self, text: str) -> set[str]:
        """Extract technology mentions from resume text."""
        techs = set()
        known_techs = {
            'python', 'javascript', 'typescript', 'react', 'django', 'fastapi',
            'postgresql', 'mongodb', 'redis', 'docker', 'kubernetes', 'aws',
            'git', 'linux', 'sql', 'nosql', 'graphql', 'rest', 'api',
            'microservices', 'ci/cd', 'terraform', 'ansible',
            'langchain', 'ollama', 'rag', 'llm', 'vector', 'embedding',
            'next.js', 'nextjs', 'tailwind', 'framer motion', 'gsap',
        }

        text_lower = text.lower()
        for tech in known_techs:
            if tech in text_lower:
                techs.add(tech)

        return techs

    def _calculate_ats_score(self, text: str) -> float:
        """Calculate ATS compatibility score."""
        score = 1.0

        # Check for standard sections
        sections = ['experience', 'education', 'skills', 'projects']
        for section in sections:
            if section not in text.lower():
                score -= 0.1

        # Check for bullet points
        if '•' not in text and '-' not in text:
            score -= 0.1

        # Check for contact info
        if '@' not in text:
            score -= 0.1

        # Reasonable length
        word_count = len(text.split())
        if word_count < 200:
            score -= 0.1
        elif word_count > 800:
            score -= 0.1

        return max(0.0, score)

    def _format_verification_report(self, report: ResumeVerificationReport) -> str:
        """Format verification report as text."""
        lines = [
            "RESUME VERIFICATION REPORT",
            f"Resume: {report.resume_id}",
            f"Job: {report.job_id}",
            f"Master: {report.master_resume_id}",
            "",
            "FACT CHECKS:",
            f"  Companies verified: {report.companies_verified}",
            f"  Roles verified: {report.roles_verified}",
            f"  Technologies verified: {report.technologies_verified}",
            "",
        ]

        if report.invented_companies:
            lines.append(f"  INVENTED COMPANIES: {', '.join(report.invented_companies)}")
        if report.invented_roles:
            lines.append(f"  INVENTED ROLES: {', '.join(report.invented_roles)}")
        if report.invented_technologies:
            lines.append(f"  INVENTED TECHNOLOGIES: {', '.join(report.invented_technologies[:10])}")

        lines.extend([
            "",
            "SCORES:",
            f"  Fact preservation: {report.overall_fact_score:.0%}",
            f"  ATS compatibility: {report.ats_score:.0%}",
            f"  PASSED: {report.passed}",
        ])

        return "\n".join(lines)

    # ============================================================
    # Intelligence-Based Tailoring (New Engine)
    # ============================================================

    def tailor_with_intelligence(
        self,
        job_analysis: JobAnalysis,
        master_resume: MasterResume = None,
    ) -> tuple[TailoredResume, ResumePlan]:
        """Create tailored resume using the new intelligence engine.

        This method uses the ResumeIntelligenceEngine for aggressive
        JD-aware rewriting, factual validation, and structured planning.

        Returns:
            Tuple of (TailoredResume, ResumePlan)
        """

        # Lazy import to avoid circular dependency
        from apps.application_intelligence.resume.intelligence import (
            ResumeIntelligenceEngine,
        )

        # Create intelligence engine
        intelligence = ResumeIntelligenceEngine(
            candidate_profile=self.profile,
            evidence_repo=self.evidence_repo,
            job_analysis=job_analysis,
        )

        # Generate structured resume plan
        resume_plan = intelligence.create_resume_plan()

        # Build TailoredResume from plan
        tailored = self._build_tailored_from_plan(resume_plan, job_analysis)

        # Verify using existing verification
        if master_resume is None:
            master_resume = self.load_master_resume()

        verification = self.verify_tailored_resume(tailored, master_resume)
        tailored.ats_compatibility_score = verification.ats_score
        tailored.fact_preservation_score = verification.overall_fact_score
        tailored.relevance_score = resume_plan.keyword_coverage.get("required_coverage_pct", 0) / 100
        tailored.verification_report = self._format_verification_report(verification)
        tailored.verified_at = datetime.utcnow()

        return tailored, resume_plan

    def _build_tailored_from_plan(
        self,
        plan: ResumePlan,
        job_analysis: JobAnalysis,
    ) -> TailoredResume:
        """Build TailoredResume object from ResumePlan."""

        # Build sections from plan
        sections = {}

        # Header
        sections[ResumeSection.HEADER] = SectionTailoring(
            section=ResumeSection.HEADER,
            original_content="",
            tailored_content=f"{self.profile.identity.full_name}\n{self.profile.contact.email} | {self.profile.contact.phone}\n{self.profile.contact.linkedin} | {self.profile.contact.github}",
            actions=[TailoringAction.KEEP],
            relevance_score=1.0,
        )

        # Summary
        sections[ResumeSection.SUMMARY] = SectionTailoring(
            section=ResumeSection.SUMMARY,
            original_content="",
            tailored_content=plan.professional_summary,
            actions=[TailoringAction.REWRITE],
            relevance_score=0.9,
        )

        # Experience
        exp_content = self._format_experiences_for_plan(plan.selected_experiences)
        sections[ResumeSection.EXPERIENCE] = SectionTailoring(
            section=ResumeSection.EXPERIENCE,
            original_content="",
            tailored_content=exp_content,
            actions=[TailoringAction.REWRITE, TailoringAction.REORDER],
            bullet_optimizations=[
                BulletOptimization(
                    original_bullet=b.original_text,
                    optimized_bullet=b.tailored_text,
                    action=TailoringAction.REWRITE,
                    evidence_ids=b.evidence_ids,
                    job_relevance_score=b.relevance_score,
                    preserves_facts=b.factual_validation_status == "VERIFIED",
                    fact_changes=[b.factual_validation_status] if b.factual_validation_status != "VERIFIED" else [],
                )
                for b in plan.rewritten_bullets if b.source_entity_id.startswith("emp_")
            ],
            relevance_score=0.95,
        )

        # Projects
        proj_content = self._format_projects_for_plan(plan.selected_projects)
        sections[ResumeSection.PROJECTS] = SectionTailoring(
            section=ResumeSection.PROJECTS,
            original_content="",
            tailored_content=proj_content,
            actions=[TailoringAction.REWRITE, TailoringAction.REORDER],
            bullet_optimizations=[
                BulletOptimization(
                    original_bullet=b.original_text,
                    optimized_bullet=b.tailored_text,
                    action=TailoringAction.REWRITE,
                    evidence_ids=b.evidence_ids,
                    job_relevance_score=b.relevance_score,
                    preserves_facts=b.factual_validation_status == "VERIFIED",
                    fact_changes=[b.factual_validation_status] if b.factual_validation_status != "VERIFIED" else [],
                )
                for b in plan.rewritten_bullets if b.source_entity_id.startswith("proj_")
            ],
            relevance_score=0.9,
        )

        # Skills
        skills_content = ", ".join(plan.selected_skills)
        sections[ResumeSection.SKILLS] = SectionTailoring(
            section=ResumeSection.SKILLS,
            original_content="",
            tailored_content=skills_content,
            actions=[TailoringAction.REORDER],
            relevance_score=0.85,
        )

        # Education (keep as-is)
        edu_content = self._format_education()
        sections[ResumeSection.EDUCATION] = SectionTailoring(
            section=ResumeSection.EDUCATION,
            original_content="",
            tailored_content=edu_content,
            actions=[TailoringAction.KEEP],
            relevance_score=0.7,
        )

        # Build full text in planned order
        full_text_parts = []
        for section in plan.reordered_sections:
            if section in sections:
                full_text_parts.append(sections[section].tailored_content)

        full_text = "\n\n".join(full_text_parts)

        # Collect all evidence IDs
        all_evidence_ids = []
        for bullet in plan.rewritten_bullets:
            all_evidence_ids.extend(bullet.evidence_ids)

        return TailoredResume(
            resume_id=f"tailored_intel_{job_analysis.job_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            master_resume_id="master_from_profile",
            job_id=job_analysis.job_id,
            job_title=job_analysis.title,
            company_name=job_analysis.company,
            full_text=full_text,
            sections=sections,
            evidence_ids_used=list(set(all_evidence_ids)),
            job_requirements_matched=plan.keyword_coverage.get("required_matched", []),
            job_requirements_missing=plan.keyword_coverage.get("required_missing", []),
        )

    def _format_experiences_for_plan(self, experience_ids: list[str]) -> str:
        """Format selected experiences for resume."""
        lines = []

        for exp_id in experience_ids:
            emp = next((e for e in self.profile.employment if e.experience_id == exp_id), None)
            if not emp:
                continue

            lines.append(f"{emp.company} — {emp.role} — {emp.start_date} to {'Present' if emp.is_current else emp.end_date}")

            # Find tailored bullets for this experience
            for emp in self.profile.employment:
                if emp.experience_id == exp_id:
                    for i, bullet in enumerate(emp.responsibilities + emp.achievements):
                        # This would ideally use the tailored version from plan
                        lines.append(f"• {bullet}")

            lines.append("")

        return "\n".join(lines).strip()

    def _format_projects_for_plan(self, project_ids: list[str]) -> str:
        """Format selected projects for resume."""
        lines = []

        for proj_id in project_ids:
            proj = next((p for p in self.profile.projects if p.project_id == proj_id), None)
            if not proj:
                continue

            lines.append(proj.name)
            if proj.description:
                lines.append(proj.description)
            if proj.technologies:
                lines.append(f"Technologies: {', '.join(proj.technologies)}")
            for outcome in proj.outcomes:
                lines.append(f"• {outcome}")
            lines.append("")

        return "\n".join(lines).strip()

    def _format_education(self) -> str:
        """Format education section."""
        lines = []

        for edu in self.profile.education:
            lines.append(f"{edu.institution}")
            lines.append(f"{edu.degree} in {edu.field_of_study}")
            if edu.cgpa:
                lines.append(f"CGPA: {edu.cgpa}/{edu.cgpa_scale}")
            if edu.graduation_year:
                lines.append(f"Expected: {edu.graduation_year}")
            lines.append("")

        return "\n".join(lines).strip()
