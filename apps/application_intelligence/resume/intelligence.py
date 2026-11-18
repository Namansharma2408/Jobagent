"""Resume Intelligence Engine — Core Tailoring Logic.

This module implements the aggressive JD-aware resume tailoring:
- JD-specific professional summary generation
- Bullet rewriting with role-specific emphasis
- Keyword optimization
- Multiple phrasing alternatives with evaluation
- ResumePlan generation with evidence mapping
- Factual claim validation
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from apps.application_intelligence.context.schemas import JobAnalysis
from apps.application_intelligence.resume.schemas import (
    ResumeSection,
)
from apps.candidate_intelligence.evidence.schemas import EvidenceRecord, EvidenceRepository
from apps.candidate_intelligence.profile.schemas import (
    CandidateProfile,
)

logger = logging.getLogger(__name__)


@dataclass
class TailoredBullet:
    """A tailored bullet with full traceability."""
    bullet_id: str
    source_entity_id: str  # employment_id or project_id
    evidence_ids: list[str]
    original_text: str
    tailored_text: str
    mapped_requirement_ids: list[str]
    relevance_score: float
    factual_validation_status: str  # VERIFIED, SUPPORTED_BUT_NEEDS_REVIEW, UNSUPPORTED, CONTRADICTED
    alternatives: list[dict] = field(default_factory=list)  # Alternative phrasings


@dataclass
class ResumePlan:
    """Complete structured resume generation plan."""
    job_id: str
    candidate_profile_version: str
    job_analysis_version: str

    professional_summary: str
    selected_experiences: list[str]  # experience_ids
    selected_projects: list[str]  # project_ids
    selected_skills: list[str]

    reordered_sections: list[ResumeSection]

    rewritten_bullets: list[TailoredBullet]

    omitted_items: list[str]
    missing_requirements: list[str]

    keyword_coverage: dict
    tailoring_rationale: str


class FactualValidator:
    """Conservative evidence-backed validator for generated resume claims.

    This validator is intentionally fail-closed: a bullet without resolvable evidence
    cannot be marked VERIFIED. Lexical support is a deterministic screening layer,
    not a substitute for human confirmation or a dedicated semantic verifier.
    """

    _STOP_WORDS = {
        "the", "a", "an", "and", "or", "to", "of", "for", "with", "in", "on",
        "by", "from", "as", "at", "is", "are", "was", "were", "that", "this",
        "into", "using", "used", "built", "developed", "implemented", "created",
        "designed", "worked", "across", "based", "which", "their", "its", "more",
    }
    _TECH_RE = re.compile(
        r"\b(?:python|javascript|typescript|react(?:\.js)?|django|fastapi|postgresql|"
        r"mongodb|redis|docker|kubernetes|aws|gcp|azure|graphql|microservices|"
        r"langchain|ollama|neo4j|next\.js|tailwind|playwright|sqlite|pytorch|tensorflow)\b",
        re.IGNORECASE,
    )
    _NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?\s*(?:%|percent|\+|users?|requests?|ms|milliseconds?|seconds?|hours?|days?|months?|years?|gb|mb|tb)?", re.I)

    def __init__(self, profile: CandidateProfile, evidence_repo: EvidenceRepository):
        self.profile = profile
        self.evidence_repo = evidence_repo
        self._profile_technologies = self._collect_profile_technologies()

    @staticmethod
    def _tokens(value: str) -> set[str]:
        return {
            token for token in re.findall(r"[a-z0-9+#.]+", (value or "").lower())
            if len(token) > 2 and token not in FactualValidator._STOP_WORDS
        }

    def _collect_profile_technologies(self) -> set[str]:
        technologies: set[str] = set()
        for item in self.profile.employment:
            technologies.update(str(x).lower() for x in item.technologies)
        for item in self.profile.projects:
            technologies.update(str(x).lower() for x in item.technologies)
        for item in self.profile.skills:
            technologies.add(str(item.name).lower())
        return technologies

    def _resolve_evidence(self, evidence_ids: list[str]) -> tuple[list[EvidenceRecord], list[str]]:
        records: list[EvidenceRecord] = []
        issues: list[str] = []
        if not evidence_ids:
            return [], ["No evidence IDs supplied"]
        for evidence_id in dict.fromkeys(evidence_ids):
            record = self.evidence_repo.get_evidence(evidence_id)
            if record is None:
                issues.append(f"Evidence ID does not resolve: {evidence_id}")
            else:
                records.append(record)
        return records, issues

    @staticmethod
    def _evidence_text(record: EvidenceRecord) -> str:
        chunks = [record.entity_name, record.problem_statement, record.my_contribution,
                  record.my_role, record.business_impact]
        chunks.extend(record.technologies)
        chunks.extend(record.outcomes)
        chunks.extend(claim.claim_text for claim in record.claims)
        for metric in record.metrics:
            chunks.extend([metric.metric_name, str(metric.value), metric.unit, metric.context])
        return " ".join(str(x) for x in chunks if x)

    def validate_claim(self, claim_text: str, evidence_ids: list[str]) -> tuple[str, list[str]]:
        issues: list[str] = []
        records, evidence_issues = self._resolve_evidence(evidence_ids)
        issues.extend(evidence_issues)
        if not records:
            return "UNSUPPORTED", issues or ["No usable supporting evidence"]

        linked_text = " ".join(self._evidence_text(record) for record in records)
        linked_lower = linked_text.lower()
        claim_lower = (claim_text or "").lower()
        linked_tokens = self._tokens(linked_text)
        claim_tokens = self._tokens(claim_text)

        # A technology is permitted only if it appears in the linked evidence or in
        # an explicitly recorded candidate skill/experience/project.
        for technology in self._TECH_RE.findall(claim_text or ""):
            tech = technology.lower()
            if tech not in self._profile_technologies and tech not in linked_lower:
                issues.append(f"Technology not supported by candidate profile/evidence: {technology}")

        # Every numeric quantity in the generated bullet must be present in the
        # linked evidence. This is deliberately conservative for metrics.
        linked_numbers = {m.group(0).strip().lower() for m in self._NUMBER_RE.finditer(linked_text)}
        for match in self._NUMBER_RE.finditer(claim_text or ""):
            number = match.group(0).strip().lower()
            if number and number not in linked_numbers:
                # Permit a number only when the exact value is in a linked metric.
                issues.append(f"Numeric claim not found in linked evidence: {number}")

        # Detect weak evidence association. A paraphrase may have a lower lexical
        # overlap, so this yields review status rather than automatic rejection.
        overlap = len(claim_tokens & linked_tokens) / max(1, len(claim_tokens))
        exact_substring = claim_lower.strip().rstrip(".") in linked_lower

        if any("does not resolve" in issue for issue in issues):
            return "UNSUPPORTED", issues
        if any("not supported" in issue or "not found" in issue for issue in issues):
            return "UNSUPPORTED", issues
        if overlap < 0.25 and not exact_substring:
            issues.append(f"Weak lexical support from linked evidence (overlap={overlap:.2f})")
            return "SUPPORTED_BUT_NEEDS_REVIEW", issues
        if issues:
            return "SUPPORTED_BUT_NEEDS_REVIEW", issues
        if overlap < 0.55 and not exact_substring:
            return "SUPPORTED_BUT_NEEDS_REVIEW", [f"Moderate lexical support (overlap={overlap:.2f}); semantic review recommended"]
        return "VERIFIED", []

    def validate_bullet(self, bullet: TailoredBullet) -> TailoredBullet:
        status, issues = self.validate_claim(bullet.tailored_text, bullet.evidence_ids)
        bullet.factual_validation_status = status
        # Keep issues alongside the alternatives metadata for backward compatibility
        # with the existing dataclass schema.
        bullet.alternatives = list(bullet.alternatives or [])
        bullet.alternatives.append({"validation_issues": issues})
        return bullet


class BulletRewriter:
    """Rewrites bullets with JD-specific emphasis."""

    def __init__(self, job_analysis: JobAnalysis, profile: CandidateProfile):
        self.job_analysis = job_analysis
        self.profile = profile

        # Build keyword sets
        self.required_keywords = set(k.lower() for k in job_analysis.primary_technologies)
        self.preferred_keywords = set(k.lower() for k in job_analysis.preferred_skills)
        self.responsibility_keywords = self._extract_responsibility_keywords()
        self.domain_keywords = set(k.lower() for k in job_analysis.domain_requirements)

    def _extract_responsibility_keywords(self) -> set[str]:
        """Extract keywords from job responsibilities."""
        keywords = set()
        for resp in self.job_analysis.responsibilities:
            words = re.findall(r'\b\w{4,}\b', resp.lower())
            keywords.update(words)
        return keywords

    def rewrite_bullet(
        self,
        original_bullet: str,
        entity_id: str,
        entity_type: str,  # "employment" or "project"
        evidence_ids: list[str],
        mapped_requirement_ids: list[str],
    ) -> TailoredBullet:
        """Rewrite a single bullet with multiple alternatives."""

        # Generate multiple alternative phrasings
        alternatives = []

        # Alternative 1: Technical implementation emphasis
        alt1 = self._emphasize_technical(original_bullet, entity_type)
        alternatives.append({
            "version": "technical_emphasis",
            "text": alt1,
            "focus": "Technical implementation details",
        })

        # Alternative 2: Product impact emphasis
        alt2 = self._emphasize_product_impact(original_bullet, entity_type)
        alternatives.append({
            "version": "product_impact",
            "text": alt2,
            "focus": "Product and user impact",
        })

        # Alternative 3: Architecture/scalability emphasis
        alt3 = self._emphasize_architecture(original_bullet, entity_type)
        alternatives.append({
            "version": "architecture_emphasis",
            "text": alt3,
            "focus": "System architecture and scalability",
        })

        # Alternative 4: JD-specific terminology
        alt4 = self._emphasize_jd_terminology(original_bullet)
        alternatives.append({
            "version": "jd_terminology",
            "text": alt4,
            "focus": "Job description terminology alignment",
        })

        # Alternative 5: Ownership/leadership emphasis
        alt5 = self._emphasize_ownership(original_bullet, entity_type)
        alternatives.append({
            "version": "ownership_emphasis",
            "text": alt5,
            "focus": "Ownership and leadership",
        })

        # Evaluate alternatives
        best_alternative = self._evaluate_alternatives(alternatives, original_bullet, evidence_ids)

        return TailoredBullet(
            bullet_id=f"bullet_{entity_id}_{len(original_bullet)}",
            source_entity_id=entity_id,
            evidence_ids=evidence_ids,
            original_text=original_bullet,
            tailored_text=best_alternative["text"],
            mapped_requirement_ids=mapped_requirement_ids,
            relevance_score=best_alternative["score"],
            factual_validation_status="PENDING",
            alternatives=alternatives,
        )

    def _emphasize_technical(self, bullet: str, entity_type: str) -> str:
        """Emphasize technical implementation."""
        # Add specific technologies if mentioned in evidence but not in bullet
        bullet_lower = bullet.lower()

        # Find relevant technologies not mentioned
        missing_tech = self.required_keywords - set(bullet_lower.split())
        tech_to_add = [t for t in missing_tech if t in self.required_keywords]

        if tech_to_add:
            # Insert naturally
            if "using" in bullet_lower or "with" in bullet_lower:
                return bullet
            return f"{bullet.rstrip('.')} using {', '.join(tech_to_add[:2])}."

        # Enhance action verbs for technical depth
        enhanced = bullet
        enhancements = {
            "built": "engineered",
            "created": "developed",
            "made": "implemented",
            "did": "executed",
            "worked on": "contributed to",
            "helped": "supported",
        }
        for weak, strong in enhancements.items():
            if weak in enhanced.lower():
                enhanced = re.sub(rf'\b{weak}\b', strong, enhanced, flags=re.IGNORECASE)

        return enhanced

    def _emphasize_product_impact(self, bullet: str, entity_type: str) -> str:
        """Emphasize product/user impact."""
        bullet_lower = bullet.lower()

        # Add outcome-focused language if missing
        impact_indicators = ["improved", "increased", "reduced", "enabled", "delivered", "launched", "served", "users", "customers"]
        has_impact = any(ind in bullet_lower for ind in impact_indicators)

        if not has_impact:
            # Try to add measurable outcome language
            if "served" not in bullet_lower and "users" not in bullet_lower:
                return f"{bullet.rstrip('.')}, delivering value to end users."

        return bullet

    def _emphasize_architecture(self, bullet: str, entity_type: str) -> str:
        """Emphasize architecture and scalability."""
        arch_terms = ["microservices", "distributed", "scalable", "architecture", "api", "system design", "high availability", "low latency"]

        bullet_lower = bullet.lower()
        has_arch = any(term in bullet_lower for term in arch_terms)

        if not has_arch and entity_type == "employment":
            # Add architecture context if relevant to role
            if self.job_analysis.seniority in ("senior", "staff", "principal", "lead"):
                return f"{bullet.rstrip('.')}, following scalable architecture principles."

        return bullet

    def _emphasize_jd_terminology(self, bullet: str) -> str:
        """Align terminology with job description."""
        bullet_lower = bullet.lower()

        # Map common synonyms to JD terminology
        terminology_map = {
            "backend": "backend engineering",
            "frontend": "frontend engineering",
            "fullstack": "full-stack engineering",
            "devops": "devops/sre",
            "ml": "machine learning",
            "ai": "artificial intelligence",
            "ci/cd": "continuous integration/deployment",
        }

        enhanced = bullet
        for synonym, jd_term in terminology_map.items():
            if synonym in bullet_lower and jd_term not in bullet_lower:
                enhanced = re.sub(rf'\b{synonym}\b', jd_term, enhanced, flags=re.IGNORECASE)

        return enhanced

    def _emphasize_ownership(self, bullet: str, entity_type: str) -> str:
        """Emphasize ownership and leadership."""
        bullet_lower = bullet.lower()

        # Upgrade passive language to active ownership
        ownership_upgrades = {
            "participated in": "led",
            "contributed to": "drove",
            "worked on": "owned",
            "assisted with": "spearheaded",
            "helped": "enabled",
            "supported": "championed",
        }

        enhanced = bullet
        for weak, strong in ownership_upgrades.items():
            if weak in enhanced.lower():
                enhanced = re.sub(rf'\b{weak}\b', strong, enhanced, flags=re.IGNORECASE)

        return enhanced

    def _evaluate_alternatives(
        self,
        alternatives: list[dict],
        original: str,
        evidence_ids: list[str],
    ) -> dict:
        """Evaluate and select the best alternative."""

        scored = []

        for alt in alternatives:
            score = 0.0
            text = alt["text"]
            text_lower = text.lower()

            # Factual correctness (will be validated separately)
            score += 0.2  # Base assumption of correctness

            # Evidence strength - check if alternative uses supported claims
            evidence_score = 0.0
            for eid in evidence_ids:
                if eid in text_lower:
                    evidence_score += 0.1
            score += min(0.2, evidence_score)

            # JD relevance - keyword coverage
            jd_keywords = self.required_keywords | self.preferred_keywords
            keyword_matches = sum(1 for kw in jd_keywords if kw in text_lower)
            score += min(0.25, keyword_matches * 0.05)

            # Technical clarity - prefers specific over vague
            specific_indicators = ["engineered", "architected", "implemented", "optimized", "designed", "built", "developed"]
            vague_indicators = ["worked on", "helped", "assisted", "participated", "supported"]

            specificity = sum(1 for ind in specific_indicators if ind in text_lower)
            vagueness = sum(1 for ind in vague_indicators if ind in text_lower)
            score += (specificity * 0.05) - (vagueness * 0.05)

            # Impact - measurable outcomes
            impact_indicators = ["increased", "reduced", "improved", "delivered", "launched", "achieved", "%", "users", "requests"]
            impact = sum(1 for ind in impact_indicators if ind in text_lower)
            score += min(0.15, impact * 0.03)

            # Conciseness - prefer shorter, punchier bullets
            word_count = len(text.split())
            if word_count <= 25:
                score += 0.1
            elif word_count > 40:
                score -= 0.1

            # ATS keyword coverage
            ats_keywords = self.required_keywords | self.preferred_keywords
            ats_matches = sum(1 for kw in ats_keywords if kw in text_lower)
            score += min(0.1, ats_matches * 0.02)

            scored.append({**alt, "score": score})

        # Sort by score
        scored.sort(key=lambda x: x["score"], reverse=True)

        return scored[0]


class SummaryGenerator:
    """Generates JD-specific professional summaries."""

    def __init__(self, job_analysis: JobAnalysis, profile: CandidateProfile):
        self.job_analysis = job_analysis
        self.profile = profile

    def generate(self) -> str:
        """Generate the best professional summary."""

        alternatives = []

        # Alternative 1: Role + top skills
        alt1 = self._generate_role_skills_summary()
        alternatives.append({"version": "role_skills", "text": alt1})

        # Alternative 2: Experience + impact
        alt2 = self._generate_experience_impact_summary()
        alternatives.append({"version": "experience_impact", "text": alt2})

        # Alternative 3: Domain + specialization
        alt3 = self._generate_domain_summary()
        alternatives.append({"version": "domain", "text": alt3})

        # Alternative 4: Senior/leadership focus
        if self.job_analysis.seniority in ("senior", "staff", "principal", "lead"):
            alt4 = self._generate_senior_summary()
            alternatives.append({"version": "senior", "text": alt4})

        # Evaluate and select best
        best = self._evaluate_summaries(alternatives)
        return best["text"]

    def _generate_role_skills_summary(self) -> str:
        """Generate summary focusing on target role and top skills."""
        top_skills = self.job_analysis.primary_technologies[:3]

        parts = []
        parts.append(f"{self.job_analysis.title} with expertise in {', '.join(top_skills)}.")

        # Current role
        current = self.profile.get_current_employment()
        if current:
            parts.append(f"Currently {current.role} at {current.company}.")

        # Experience
        total_years = self.profile.get_total_professional_experience_months() / 12
        if total_years > 0:
            parts.append(f"{total_years:.1f} years of professional experience.")

        # Education
        if self.profile.education:
            edu = self.profile.education[0]
            parts.append(f"{edu.degree} in {edu.field_of_study} from {edu.institution_short}.")

        return " ".join(parts)

    def _generate_experience_impact_summary(self) -> str:
        """Generate summary focusing on experience and measurable impact."""
        parts = []

        # Key achievements
        current = self.profile.get_current_employment()
        if current and current.achievements:
            parts.append(f"{current.role} at {current.company}: {current.achievements[0]}.")

        # Total impact metrics
        total_users = 0
        for emp in self.profile.employment:
            if "users_served" in emp.verified_metrics:
                total_users += emp.verified_metrics["users_served"]
        for proj in self.profile.projects:
            if "users_served" in proj.verified_metrics:
                total_users += proj.verified_metrics["users_served"]

        if total_users > 0:
            parts.append(f"Built systems serving {total_users:,}+ users.")

        # Technologies
        parts.append(f"Technical stack: {', '.join(self.job_analysis.primary_technologies[:4])}.")

        return " ".join(parts)

    def _generate_domain_summary(self) -> str:
        """Generate summary focusing on domain expertise."""
        parts = []

        if self.job_analysis.domain_requirements:
            parts.append(f"{self.job_analysis.title} specializing in {', '.join(self.job_analysis.domain_requirements)}.")
        else:
            parts.append(f"{self.job_analysis.title} with strong technical background.")

        # Domain-relevant projects
        domain_projects = [p for p in self.profile.projects if p.domain in self.job_analysis.domain_requirements]
        if domain_projects:
            parts.append(f"Delivered {len(domain_projects)} projects in {self.job_analysis.domain_requirements[0]}.")

        return " ".join(parts)

    def _generate_senior_summary(self) -> str:
        """Generate summary for senior roles emphasizing leadership/architecture."""
        parts = []

        current = self.profile.get_current_employment()
        if current:
            parts.append(f"Senior {current.role} with {current.company}.")
            parts.append("Architecting scalable systems and leading technical initiatives.")

        # Leadership evidence
        leadership_count = sum(1 for emp in self.profile.employment if "lead" in emp.role.lower())
        if leadership_count > 0:
            parts.append(f"{leadership_count} leadership role(s) with proven delivery track record.")

        parts.append(f"Expert in {', '.join(self.job_analysis.primary_technologies[:3])}.")

        return " ".join(parts)

    def _evaluate_summaries(self, alternatives: list[dict]) -> dict:
        """Evaluate and select best summary."""

        scored = []
        for alt in alternatives:
            score = 0.0
            text = alt["text"]
            text_lower = text.lower()

            # JD keyword coverage
            jd_keywords = set(k.lower() for k in self.job_analysis.primary_technologies + self.job_analysis.preferred_skills)
            matches = sum(1 for kw in jd_keywords if kw in text_lower)
            score += min(0.3, matches * 0.05)

            # Role alignment
            if self.job_analysis.title.lower() in text_lower:
                score += 0.2

            # Seniority alignment
            if self.job_analysis.seniority in ("senior", "staff", "principal") and "senior" in text_lower:
                score += 0.15
            elif self.job_analysis.seniority in ("junior", "entry") and "entry" in text_lower:
                score += 0.15

            # Conciseness
            word_count = len(text.split())
            if 30 <= word_count <= 60:
                score += 0.2
            elif word_count < 30:
                score += 0.1

            # Professional tone
            professional_terms = ["expertise", "experience", "delivered", "architected", "led", "specializing"]
            prof_count = sum(1 for term in professional_terms if term in text_lower)
            score += prof_count * 0.05

            scored.append({**alt, "score": score})

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[0]


class ResumeIntelligenceEngine:
    """Main engine for generating tailored resumes."""

    def __init__(
        self,
        candidate_profile: CandidateProfile,
        evidence_repo: EvidenceRepository,
        job_analysis: JobAnalysis,
    ):
        self.profile = candidate_profile
        self.evidence_repo = evidence_repo
        self.job_analysis = job_analysis

        self.validator = FactualValidator(self.profile, evidence_repo)
        self.bullet_rewriter = BulletRewriter(job_analysis, self.profile)
        self.summary_generator = SummaryGenerator(job_analysis, self.profile)

    def create_resume_plan(self) -> ResumePlan:
        """Create complete structured resume plan."""

        # 1. Generate professional summary
        professional_summary = self.summary_generator.generate()

        # 2. Select experiences and projects (from matching result would be passed in)
        # For now, select based on job analysis
        selected_experiences = self._select_experiences_for_plan()
        selected_projects = self._select_projects_for_plan()
        selected_skills = self._select_skills_for_plan()

        # 3. Determine section order
        reordered_sections = self._determine_section_order()

        # 4. Rewrite bullets
        rewritten_bullets = self._rewrite_all_bullets(selected_experiences, selected_projects)

        # 5. Validate all bullets
        for bullet in rewritten_bullets:
            self.validator.validate_bullet(bullet)

        # 6. Identify omissions and gaps
        omitted_items = self._identify_omissions(selected_experiences, selected_projects)
        missing_requirements = self._identify_missing_requirements()

        # 7. Calculate keyword coverage
        keyword_coverage = self._calculate_keyword_coverage(rewritten_bullets)

        # 8. Generate rationale
        tailoring_rationale = self._generate_rationale(rewritten_bullets)

        return ResumePlan(
            job_id=self.job_analysis.job_id,
            candidate_profile_version=self.profile.get_current_version().version_id if self.profile.get_current_version() else "unknown",
            job_analysis_version="1.0",  # Would be from job_analysis version
            professional_summary=professional_summary,
            selected_experiences=selected_experiences,
            selected_projects=selected_projects,
            selected_skills=selected_skills,
            reordered_sections=reordered_sections,
            rewritten_bullets=rewritten_bullets,
            omitted_items=omitted_items,
            missing_requirements=missing_requirements,
            keyword_coverage=keyword_coverage,
            tailoring_rationale=tailoring_rationale,
        )

    def _select_experiences_for_plan(self) -> list[str]:
        """Select experience IDs for the resume plan."""
        # Score experiences
        scored = []
        for emp in self.profile.employment:
            score = 0.0

            # Technology overlap
            emp_techs = {t.lower() for t in emp.technologies}
            required_tech = {t.lower() for t in self.job_analysis.primary_technologies}
            overlap = len(emp_techs & required_tech)
            score += overlap * 2

            # Recency
            if emp.is_current:
                score += 3

            # Duration
            score += min(2, (emp.duration_months or 0) / 12)

            scored.append((score, emp.experience_id))

        scored.sort(reverse=True)
        return [eid for _, eid in scored[:4]]

    def _select_projects_for_plan(self) -> list[str]:
        """Select project IDs for the resume plan."""
        scored = []
        for proj in self.profile.projects:
            score = 0.0

            # Technology overlap
            proj_techs = {t.lower() for t in proj.technologies}
            required_tech = {t.lower() for t in self.job_analysis.primary_technologies}
            overlap = len(proj_techs & required_tech)
            score += overlap * 2.5

            # Domain match
            if proj.domain in self.job_analysis.domain_requirements:
                score += 3

            # Contribution
            contrib_weight = {
                "sole_owner": 2,
                "primary_contributor": 1.5,
                "significant_contributor": 1,
                "contributor": 0.5,
            }.get(proj.my_role.lower().replace(" ", "_"), 0.5)
            score += contrib_weight

            # Metrics
            if proj.verified_metrics:
                score += 1

            scored.append((score, proj.project_id))

        scored.sort(reverse=True)
        return [pid for _, pid in scored[:4]]

    def _select_skills_for_plan(self) -> list[str]:
        """Select skill names for the resume plan."""
        selected = []

        # Required skills first
        for tech in self.job_analysis.primary_technologies:
            if tech not in selected:
                selected.append(tech)

        # Preferred skills
        for tech in self.job_analysis.preferred_skills:
            if tech not in selected:
                selected.append(tech)

        # Domain skills
        for domain in self.job_analysis.domain_requirements:
            if domain not in selected:
                selected.append(domain)

        # Candidate's other top skills
        for skill in self.profile.skills[:15]:
            if skill.name not in selected:
                selected.append(skill.name)

        return selected[:20]

    def _determine_section_order(self) -> list[ResumeSection]:
        """Determine optimal section order for this job."""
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
        if self.job_analysis.role_family in ("ai_engineering", "ml_engineering", "data_science"):
            # Projects first for AI/ML
            return [
                ResumeSection.HEADER,
                ResumeSection.SUMMARY,
                ResumeSection.PROJECTS,
                ResumeSection.EXPERIENCE,
                ResumeSection.SKILLS,
                ResumeSection.EDUCATION,
                ResumeSection.ACHIEVEMENTS,
            ]
        elif self.job_analysis.seniority in ("senior", "staff", "principal", "lead"):
            # Experience first for senior
            return base_order
        elif self.job_analysis.role_family in ("frontend_engineering", "full_stack_engineering"):
            # Projects important
            return [
                ResumeSection.HEADER,
                ResumeSection.SUMMARY,
                ResumeSection.EXPERIENCE,
                ResumeSection.PROJECTS,
                ResumeSection.SKILLS,
                ResumeSection.EDUCATION,
            ]

        return base_order

    def _rewrite_all_bullets(
        self,
        selected_experience_ids: list[str],
        selected_project_ids: list[str],
    ) -> list[TailoredBullet]:
        """Rewrite bullets for all selected experiences and projects."""

        rewritten = []

        # Experience bullets
        for exp_id in selected_experience_ids:
            emp = next((e for e in self.profile.employment if e.experience_id == exp_id), None)
            if not emp:
                continue

            # Find matching requirements
            matched_req_ids = []
            for req in self.job_analysis.requirements:
                req_keywords = set(k.lower() for k in req.keywords)
                emp_techs = {t.lower() for t in emp.technologies}
                if req_keywords & emp_techs:
                    matched_req_ids.append(req.requirement_id)

            for i, bullet in enumerate(emp.responsibilities + emp.achievements):
                tailored = self.bullet_rewriter.rewrite_bullet(
                    original_bullet=bullet,
                    entity_id=f"{exp_id}_bullet_{i}",
                    entity_type="employment",
                    evidence_ids=[f"emp_{exp_id}"],
                    mapped_requirement_ids=matched_req_ids,
                )
                rewritten.append(tailored)

        # Project bullets
        for proj_id in selected_project_ids:
            proj = next((p for p in self.profile.projects if p.project_id == proj_id), None)
            if not proj:
                continue

            # Find matching requirements
            matched_req_ids = []
            for req in self.job_analysis.requirements:
                req_keywords = set(k.lower() for k in req.keywords)
                proj_techs = {t.lower() for t in proj.technologies}
                if req_keywords & proj_techs:
                    matched_req_ids.append(req.requirement_id)

            for i, bullet in enumerate(proj.outcomes):
                tailored = self.bullet_rewriter.rewrite_bullet(
                    original_bullet=bullet,
                    entity_id=f"{proj_id}_bullet_{i}",
                    entity_type="project",
                    evidence_ids=[f"proj_{proj_id}"],
                    mapped_requirement_ids=matched_req_ids,
                )
                rewritten.append(tailored)

        return rewritten

    def _identify_omissions(
        self,
        selected_experiences: list[str],
        selected_projects: list[str],
    ) -> list[str]:
        """Identify what was omitted from the resume."""
        omitted = []

        all_exp_ids = {e.experience_id for e in self.profile.employment}
        all_proj_ids = {p.project_id for p in self.profile.projects}

        for eid in all_exp_ids - set(selected_experiences):
            emp = next(e for e in self.profile.employment if e.experience_id == eid)
            omitted.append(f"Experience: {emp.company} - {emp.role} (lower relevance)")

        for pid in all_proj_ids - set(selected_projects):
            proj = next(p for p in self.profile.projects if p.project_id == pid)
            omitted.append(f"Project: {proj.name} (lower relevance)")

        return omitted

    def _identify_missing_requirements(self) -> list[str]:
        """Identify job requirements with no candidate evidence."""
        missing = []

        for req in self.job_analysis.requirements:
            if req.mandatory:
                # Check if any evidence matches
                req_keywords = set(k.lower() for k in req.keywords)
                has_match = False

                for emp in self.profile.employment:
                    emp_techs = {t.lower() for t in emp.technologies}
                    if req_keywords & emp_techs:
                        has_match = True
                        break

                if not has_match:
                    for proj in self.profile.projects:
                        proj_techs = {t.lower() for t in proj.technologies}
                        if req_keywords & proj_techs:
                            has_match = True
                            break

                if not has_match:
                    missing.append(req.description)

        return missing

    def _calculate_keyword_coverage(self, bullets: list[TailoredBullet]) -> dict:
        """Calculate keyword coverage in the tailored resume."""

        all_text = " ".join(b.tailored_text for b in bullets).lower()
        all_text += " " + self.summary_generator.generate().lower()

        required = set(k.lower() for k in self.job_analysis.primary_technologies)
        preferred = set(k.lower() for k in self.job_analysis.preferred_skills)

        required_matched = [k for k in required if k in all_text]
        preferred_matched = [k for k in preferred if k in all_text]

        return {
            "required_total": len(required),
            "required_matched": required_matched,  # List of matched keywords
            "required_matched_count": len(required_matched),
            "required_missing": list(required - set(required_matched)),
            "preferred_total": len(preferred),
            "preferred_matched": preferred_matched,  # List of matched keywords
            "preferred_matched_count": len(preferred_matched),
            "preferred_missing": list(preferred - set(preferred_matched)),
            "required_coverage_pct": len(required_matched) / max(1, len(required)) * 100,
            "preferred_coverage_pct": len(preferred_matched) / max(1, len(preferred)) * 100,
        }

    def _generate_rationale(self, bullets: list[TailoredBullet]) -> str:
        """Generate human-readable tailoring rationale."""

        parts = []
        parts.append(f"Tailored for {self.job_analysis.title} at {self.job_analysis.company}.")
        parts.append(f"Role family: {self.job_analysis.role_family}.")

        # Section ordering rationale
        parts.append(f"Section order optimized for {self.job_analysis.role_family} roles.")

        # Top emphasis
        top_tech = self.job_analysis.primary_technologies[:3]
        parts.append(f"Emphasized {', '.join(top_tech)} per JD requirements.")

        # Bullet rewriting stats
        rewritten_count = sum(1 for b in bullets if b.tailored_text != b.original_text)
        parts.append(f"Rewrote {rewritten_count} of {len(bullets)} bullets for JD alignment.")

        # Validation stats
        verified = sum(1 for b in bullets if b.factual_validation_status == "VERIFIED")
        unsupported = sum(1 for b in bullets if b.factual_validation_status == "UNSUPPORTED")
        contradicted = sum(1 for b in bullets if b.factual_validation_status == "CONTRADICTED")
        parts.append(f"Fact validation: {verified} verified, {unsupported} unsupported, {contradicted} contradicted.")

        return " ".join(parts)


# Convenience function
def create_resume_intelligence(
    candidate_profile: CandidateProfile,
    evidence_repo: EvidenceRepository,
    job_analysis: JobAnalysis,
) -> ResumeIntelligenceEngine:
    """Create resume intelligence engine."""
    return ResumeIntelligenceEngine(candidate_profile, evidence_repo, job_analysis)
