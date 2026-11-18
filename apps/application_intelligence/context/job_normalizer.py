"""Job Context Normalizer - normalizes extracted data to canonical schema.

This module takes raw extraction results and normalizes them into the
canonical JobContext schema with proper validation, deduplication,
and cross-field consistency checks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from apps.application_intelligence.context.schemas import (
    JobContext,
    CompanyInfo,
    JobLocation,
    ExperienceRequirements,
    TechnicalRequirements,
    SkillRequirement,
    EducationRequirements,
    LegalEligibility,
    Compensation,
    ExtractionMethod,
    EvidenceBundle,
    ExtractedFact as SchemaExtractedFact,
    EvidenceQuality,
)
from apps.application_intelligence.context.evidence import (
    EvidenceBundle as EvidenceEvidenceBundle,
    ExtractedFact as EvidenceExtractedFact,
)


@dataclass
class NormalizationResult:
    """Result of normalization with any issues found."""
    job_context: JobContext
    warnings: list[str]
    normalization_notes: list[str]


class JobNormalizer:
    """Normalizes raw extraction output to canonical JobContext schema."""

    def __init__(self):
        self.warnings: list[str] = []
        self.notes: list[str] = []

    def normalize(
        self,
        raw_context: JobContext,
        evidence_bundles: dict[str, EvidenceEvidenceBundle],
    ) -> NormalizationResult:
        """Normalize a JobContext with its evidence bundles."""

        self.warnings = []
        self.notes = []

        # Create a new normalized context
        normalized = JobContext(
            job_id=raw_context.job_id,
            job_url=raw_context.job_url,
            source_board=raw_context.source_board,
            extracted_at=raw_context.extracted_at,
            raw_description=raw_context.raw_description,
            extraction_method=raw_context.extraction_method,
            extraction_confidence=raw_context.extraction_confidence,
        )

        # Normalize each component
        normalized.company = self._normalize_company(raw_context.company, evidence_bundles.get("company"))
        normalized.title = self._normalize_title(raw_context.title)
        normalized.normalized_title = self._normalize_title_for_matching(raw_context.title)
        normalized.department = raw_context.department
        normalized.job_category = raw_context.job_category
        normalized.job_family = raw_context.job_family
        normalized.description = self._normalize_description(raw_context.description)
        normalized.responsibilities = self._normalize_section(raw_context.responsibilities)
        normalized.qualifications = self._normalize_section(raw_context.qualifications)
        normalized.required_skills = self._normalize_skills_list(raw_context.required_skills)
        normalized.preferred_skills = self._normalize_skills_list(raw_context.preferred_skills)
        normalized.location = self._normalize_location(raw_context.location, evidence_bundles.get("location"))
        normalized.experience = self._normalize_experience(raw_context.experience, evidence_bundles.get("experience"))
        normalized.technical = self._normalize_technical(raw_context.technical, evidence_bundles.get("skills"))
        normalized.education = self._normalize_education(raw_context.education, evidence_bundles.get("education"))
        normalized.legal = self._normalize_legal(raw_context.legal, evidence_bundles.get("sponsorship"), evidence_bundles.get("work_authorization"))
        normalized.compensation = self._normalize_compensation(raw_context.compensation, evidence_bundles.get("salary"))
        normalized.employment_type = raw_context.employment_type
        normalized.seniority = raw_context.seniority
        normalized.work_mode = raw_context.work_mode

        # Copy metadata
        normalized.completeness = raw_context.completeness
        normalized.warnings = raw_context.warnings + self.warnings
        normalized.missing_fields = raw_context.missing_fields

        # Recalculate confidence based on evidence quality
        normalized.extraction_confidence = self._calculate_overall_confidence(evidence_bundles)

        return NormalizationResult(
            job_context=normalized,
            warnings=self.warnings,
            normalization_notes=self.notes,
        )

    def _normalize_company(self, company: CompanyInfo, evidence: Optional[EvidenceEvidenceBundle]) -> CompanyInfo:
        """Normalize company information."""
        norm = CompanyInfo(
            name=self._clean_text(company.name),
            description=self._clean_text(company.description),
            industry=self._clean_text(company.industry),
            website=self._normalize_url(company.website),
            location=self._clean_text(company.location),
            size=self._clean_text(company.size),
            source=company.source,
        )

        # Merge evidence if available
        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        return norm

    def _normalize_title(self, title: str) -> str:
        """Normalize job title - keep original but clean."""
        return self._clean_text(title)

    def _normalize_title_for_matching(self, title: str) -> str:
        """Normalize title for matching/classification (lowercase, remove fluff)."""
        if not title:
            return ""
        # Remove common prefixes/suffixes
        title = re.sub(r"^(senior|junior|lead|principal|staff)\s+", "", title, flags=re.IGNORECASE)
        title = re.sub(r"\s+(engineer|developer|programmer)$", "", title, flags=re.IGNORECASE)
        title = re.sub(r"\s*\(.*?\)\s*", " ", title)  # Remove parentheticals
        title = re.sub(r"\s+", " ", title).strip().lower()
        return title

    def _normalize_description(self, description: str) -> str:
        """Normalize job description text."""
        if not description:
            return ""
        # Clean up whitespace, remove excessive newlines
        desc = re.sub(r"\n{3,}", "\n\n", description)
        desc = re.sub(r"[ \t]+", " ", desc)
        return desc.strip()

    def _normalize_section(self, section: str) -> str:
        """Normalize a section (responsibilities, qualifications)."""
        return self._clean_text(section)

    def _normalize_skills_list(self, skills: list[str]) -> list[str]:
        """Normalize and deduplicate skills list."""
        if not skills:
            return []
        # Clean each skill
        cleaned = [self._clean_text(s) for s in skills if s and s.strip()]
        # Deduplicate case-insensitively
        seen = set()
        unique = []
        for s in cleaned:
            key = s.lower()
            if key not in seen:
                seen.add(key)
                unique.append(s)
        return unique

    def _normalize_location(self, location: JobLocation, evidence: Optional[EvidenceEvidenceBundle]) -> JobLocation:
        """Normalize job location."""
        norm = JobLocation(
            country=self._clean_text(location.country).upper() if location.country else "",
            state_region=self._clean_text(location.state_region),
            city=self._clean_text(location.city),
            work_mode=location.work_mode,
            remote_eligibility=location.remote_eligibility,
            remote_geographic_scope=self._clean_text(location.remote_geographic_scope),
            timezone_requirements=self._clean_text(location.timezone_requirements),
            relocation_requirements=self._clean_text(location.relocation_requirements),
            travel_requirements=self._clean_text(location.travel_requirements),
            onsite_attendance_requirements=self._clean_text(location.onsite_attendance_requirements),
        )

        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        # Infer country from state if missing
        if not norm.country and norm.state_region:
            us_states = {
                "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
                "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
                "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
                "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
                "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
                "DC",
            }
            if norm.state_region.upper() in us_states:
                norm.country = "US"

        return norm

    def _normalize_experience(
        self,
        experience: ExperienceRequirements,
        evidence: Optional[EvidenceEvidenceBundle],
    ) -> ExperienceRequirements:
        """Normalize experience requirements."""
        norm = ExperienceRequirements(
            minimum_years=experience.minimum_years,
            maximum_years=experience.maximum_years,
            experience_description=self._clean_text(experience.experience_description),
            required_professional_experience=self._clean_text(experience.required_professional_experience),
            preferred_professional_experience=self._clean_text(experience.preferred_professional_experience),
            relevant_technologies=self._normalize_skills_list(experience.relevant_technologies),
            domain_experience=self._clean_text(experience.domain_experience),
            leadership_requirements=self._clean_text(experience.leadership_requirements),
        )

        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        # Validate min/max consistency
        if norm.minimum_years is not None and norm.maximum_years is not None:
            if norm.minimum_years > norm.maximum_years:
                self.warnings.append(f"Experience minimum ({norm.minimum_years}) exceeds maximum ({norm.maximum_years})")
                norm.minimum_years, norm.maximum_years = norm.maximum_years, norm.minimum_years

        return norm

    def _normalize_technical(
        self,
        technical: TechnicalRequirements,
        evidence: Optional[EvidenceEvidenceBundle],
    ) -> TechnicalRequirements:
        """Normalize technical requirements - deduplicate and categorize skills."""

        def dedup_skills(skills: list[SkillRequirement]) -> list[SkillRequirement]:
            seen = set()
            unique = []
            for skill in skills:
                key = (skill.name.lower(), skill.required)
                if key not in seen:
                    seen.add(key)
                    # Normalize skill name
                    skill.name = self._normalize_skill_name(skill.name)
                    unique.append(skill)
            return unique

        norm = TechnicalRequirements(
            required_programming_languages=dedup_skills(technical.required_programming_languages),
            preferred_programming_languages=dedup_skills(technical.preferred_programming_languages),
            frameworks=dedup_skills(technical.frameworks),
            databases=dedup_skills(technical.databases),
            cloud_platforms=dedup_skills(technical.cloud_platforms),
            infrastructure=dedup_skills(technical.infrastructure),
            devops=dedup_skills(technical.devops),
            architecture=dedup_skills(technical.architecture),
            tools=dedup_skills(technical.tools),
            methodologies=dedup_skills(technical.methodologies),
            other_domain_skills=dedup_skills(technical.other_domain_skills),
        )

        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        return norm

    def _normalize_skill_name(self, name: str) -> str:
        """Normalize skill name to canonical form."""
        name = self._clean_text(name)
        # Common normalizations
        normalizations = {
            "javascript": "JavaScript",
            "typescript": "TypeScript",
            "node.js": "Node.js",
            "nodejs": "Node.js",
            "react.js": "React",
            "reactjs": "React",
            "vue.js": "Vue.js",
            "vuejs": "Vue.js",
            "next.js": "Next.js",
            "nextjs": "Next.js",
            "golang": "Go",
            "c#": "C#",
            "c++": "C++",
            "postgresql": "PostgreSQL",
            "postgres": "PostgreSQL",
            "mongo": "MongoDB",
            "k8s": "Kubernetes",
            "aws": "AWS",
            "gcp": "Google Cloud Platform",
            "azure": "Microsoft Azure",
            "ci/cd": "CI/CD",
            "cicd": "CI/CD",
        }
        lower = name.lower()
        return normalizations.get(lower, name)

    def _normalize_education(
        self,
        education: EducationRequirements,
        evidence: Optional[EvidenceEvidenceBundle],
    ) -> EducationRequirements:
        """Normalize education requirements."""
        norm = EducationRequirements(
            minimum_qualification=self._normalize_qualification(education.minimum_qualification),
            preferred_qualification=self._normalize_qualification(education.preferred_qualification),
            relevant_degrees=education.relevant_degrees,  # Already structured
            certifications=self._normalize_skills_list(education.certifications),
            other_requirements=self._clean_text(education.other_requirements),
        )

        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        return norm

    def _normalize_qualification(self, qualification: str) -> str:
        """Normalize qualification string to canonical form."""
        if not qualification:
            return ""
        qual = qualification.lower().strip()
        mappings = {
            "phd": "PhD",
            "ph.d.": "PhD",
            "doctorate": "PhD",
            "master": "Master's",
            "masters": "Master's",
            "ms": "Master's",
            "m.s.": "Master's",
            "msc": "Master's",
            "m.sc.": "Master's",
            "meng": "Master's",
            "m.eng": "Master's",
            "bachelor": "Bachelor's",
            "bachelors": "Bachelor's",
            "bs": "Bachelor's",
            "b.s.": "Bachelor's",
            "ba": "Bachelor's",
            "b.a.": "Bachelor's",
            "bsc": "Bachelor's",
            "b.sc.": "Bachelor's",
            "be": "Bachelor's",
            "b.e.": "Bachelor's",
            "btech": "Bachelor's",
            "b.tech": "Bachelor's",
            "associate": "Associate's",
            "associates": "Associate's",
            "aa": "Associate's",
            "a.a.": "Associate's",
        }
        return mappings.get(qual, qualification)

    def _normalize_legal(
        self,
        legal: LegalEligibility,
        sponsorship_evidence: Optional[EvidenceEvidenceBundle],
        work_auth_evidence: Optional[EvidenceEvidenceBundle],
    ) -> LegalEligibility:
        """Normalize legal eligibility."""
        norm = LegalEligibility(
            sponsorship_status=legal.sponsorship_status,
            sponsorship_details=self._clean_text(legal.sponsorship_details),
            work_authorization_requirements=legal.work_authorization_requirements,
            citizenship_restrictions=self._clean_text(legal.citizenship_restrictions),
            residency_restrictions=self._clean_text(legal.residency_restrictions),
            visa_transfer_requirements=self._clean_text(legal.visa_transfer_requirements),
            geographic_hiring_restrictions=self._clean_text(legal.geographic_hiring_restrictions),
            export_control_restrictions=self._clean_text(legal.export_control_restrictions),
        )

        # Merge evidence
        if sponsorship_evidence:
            for fact in sponsorship_evidence.facts:
                norm.evidence.add_fact(self._convert_fact(fact))
        if work_auth_evidence:
            for fact in work_auth_evidence.facts:
                norm.evidence.add_fact(self._convert_fact(fact))

        return norm

    def _normalize_compensation(
        self,
        compensation: Compensation,
        evidence: Optional[EvidenceEvidenceBundle],
    ) -> Compensation:
        """Normalize compensation."""
        norm = Compensation(
            minimum_salary=compensation.minimum_salary,
            maximum_salary=compensation.maximum_salary,
            currency=compensation.currency.upper() if compensation.currency else "USD",
            compensation_period=compensation.compensation_period.lower() if compensation.compensation_period else "yearly",
            bonus=self._clean_text(compensation.bonus),
            equity=self._clean_text(compensation.equity),
            benefits=self._normalize_skills_list(compensation.benefits),
            other_details=self._clean_text(compensation.other_details),
        )

        if evidence:
            norm.evidence = self._convert_evidence_bundle(evidence)

        # Validate salary range
        if norm.minimum_salary is not None and norm.maximum_salary is not None:
            if norm.minimum_salary > norm.maximum_salary:
                self.warnings.append(f"Salary minimum ({norm.minimum_salary}) exceeds maximum ({norm.maximum_salary})")
                norm.minimum_salary, norm.maximum_salary = norm.maximum_salary, norm.minimum_salary

        return norm

    def _calculate_overall_confidence(self, evidence_bundles: dict[str, EvidenceEvidenceBundle]) -> float:
        """Calculate overall extraction confidence from evidence bundles."""
        if not evidence_bundles:
            return 0.0

        total_weight = 0
        weighted_sum = 0

        # Weight important fields more heavily
        weights = {
            "title": 1.5,
            "company": 1.5,
            "location": 1.2,
            "experience": 1.2,
            "skills": 1.2,
            "employment_type": 1.0,
            "seniority": 1.0,
            "job_family": 1.0,
            "salary": 1.0,
            "sponsorship": 1.0,
            "work_authorization": 1.0,
            "education": 0.8,
            "work_mode": 0.8,
            "sections": 0.5,
        }

        for category, bundle in evidence_bundles.items():
            weight = weights.get(category, 1.0)
            if bundle.facts:
                # Use highest confidence fact in bundle
                max_conf = max(f.confidence for f in bundle.facts)
                has_explicit = any(f.is_explicit for f in bundle.facts)
                # Boost if has explicit evidence
                effective_conf = max_conf * (1.1 if has_explicit else 1.0)
                weighted_sum += effective_conf * weight
                total_weight += weight

        return weighted_sum / total_weight if total_weight > 0 else 0.0

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove zero-width chars
        text = text.replace("\u200b", "").replace("\ufeff", "")
        return text.strip()

    def _normalize_url(self, url: str) -> str:
        """Normalize URL."""
        if not url:
            return ""
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url

    def _convert_evidence_bundle(self, bundle: EvidenceEvidenceBundle) -> EvidenceBundle:
        """Convert evidence bundle format."""
        new_bundle = EvidenceBundle()
        for fact in bundle.facts:
            new_bundle.add_fact(self._convert_fact(fact))
        return new_bundle

    def _convert_fact(self, fact: EvidenceExtractedFact) -> SchemaExtractedFact:
        """Convert evidence fact format."""
        return SchemaExtractedFact(
            field_name=fact.field_name,
            value=fact.value,
            source_text=fact.source_text,
            source_section=fact.source_section,
            source_url=fact.source_url,
            extraction_method=ExtractionMethod(fact.extraction_method.value),
            confidence=fact.confidence,
            quality=EvidenceQuality(fact.quality.value),
            supporting_span=fact.supporting_span,
            is_explicit=fact.is_explicit,
            inferred_from=fact.inferred_from,
        )


def normalize_job_context(
    job_context: JobContext,
    evidence_bundles: dict[str, EvidenceEvidenceBundle],
) -> NormalizationResult:
    """Convenience function to normalize a job context."""
    normalizer = JobNormalizer()
    return normalizer.normalize(job_context, evidence_bundles)
