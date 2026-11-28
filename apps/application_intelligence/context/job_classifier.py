"""Job Classifier - classifies jobs into families, seniority, and attributes.

This module takes a normalized JobContext and produces a JobClassification
with job attributes only. Candidate compatibility is a SEPARATE operation
that takes both JobClassification and CandidateProfile.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from apps.application_intelligence.context.schemas import (
    JobContext,
    JobClassification,
    JobFamily,
    SeniorityLevel,
    EmploymentType,
    WorkMode,
    SponsorshipStatus,
    WorkAuthorizationRequirement,
    RemoteEligibility,
)


@dataclass
class ClassificationResult:
    """Result of job classification."""
    classification: JobClassification
    reasoning: dict[str, str]
    confidence: float


class JobClassifier:
    """Classifies jobs WITHOUT candidate profile dependency.

    Produces pure job classification: family, seniority, skills, work mode, etc.
    Candidate compatibility assessment is a separate step.
    """

    def __init__(self):
        # No candidate profile - pure job classification only
        pass

    def classify(self, job_context: JobContext) -> ClassificationResult:
        """Classify a job - pure job attributes only."""

        classification = JobClassification()
        reasoning = {}

        # 1. Job Family Classification
        classification.job_family, fam_reason = self._classify_job_family(job_context)
        reasoning["job_family"] = fam_reason

        # 2. Technical Specialization
        classification.technical_specialization = self._extract_specialization(job_context)
        reasoning["technical_specialization"] = f"Primary stack: {classification.technical_specialization}"

        # 3. Seniority Classification
        classification.seniority, sen_reason = self._classify_seniority(job_context)
        reasoning["seniority"] = sen_reason

        # 4. Employment Type
        classification.employment_type = job_context.employment_type
        reasoning["employment_type"] = f"Explicit: {job_context.employment_type.value}"

        # 5. Domain
        classification.domain = self._extract_domain(job_context)
        reasoning["domain"] = classification.domain or "Not identified"

        # 6. Work Arrangement
        classification.work_arrangement = job_context.work_mode
        reasoning["work_arrangement"] = job_context.work_mode.value

        # 7. Experience Level
        classification.experience_level = self._format_experience_level(job_context)
        reasoning["experience_level"] = classification.experience_level

        # 8. Technical Skill Level
        classification.technical_skill_level = self._assess_technical_level(job_context)
        reasoning["technical_skill_level"] = classification.technical_skill_level

        # 9. Geographic Restrictions
        classification.geographic_restrictions = self._extract_geo_restrictions(job_context)
        reasoning["geographic_restrictions"] = classification.geographic_restrictions or "None specified"

        # 10. Eligibility Restrictions
        classification.eligibility_restrictions = self._extract_eligibility_restrictions(job_context)
        reasoning["eligibility_restrictions"] = classification.eligibility_restrictions or "None specified"

        # 11. Required vs Preferred Skills
        classification.required_vs_preferred_skills = self._categorize_skills(job_context)
        reasoning["required_vs_preferred_skills"] = f"Required: {len(classification.required_vs_preferred_skills.get('required', []))}, Preferred: {len(classification.required_vs_preferred_skills.get('preferred', []))}"

        # 12. Quality Assessment
        classification.potential_disqualifiers = self._identify_disqualifiers(job_context)
        reasoning["potential_disqualifiers"] = "; ".join(classification.potential_disqualifiers) if classification.potential_disqualifiers else "None"

        classification.missing_information = self._identify_missing_info(job_context)
        reasoning["missing_information"] = "; ".join(classification.missing_information) if classification.missing_information else "None"

        classification.quality_warnings = job_context.warnings.copy()
        reasoning["quality_warnings"] = "; ".join(classification.quality_warnings) if classification.quality_warnings else "None"

        # 13. Fraud/Quality Detection
        classification.is_test_job = self._detect_test_job(job_context)
        classification.is_placeholder = self._detect_placeholder(job_context)
        classification.is_duplicate = False  # Would need historical data
        classification.suspicious_indicators = self._detect_suspicious_indicators(job_context)
        reasoning["suspicious_indicators"] = "; ".join(classification.suspicious_indicators) if classification.suspicious_indicators else "None"

        # Overall confidence
        confidence = self._calculate_classification_confidence(job_context, classification)

        return ClassificationResult(
            classification=classification,
            reasoning=reasoning,
            confidence=confidence,
        )

    def _classify_job_family(self, ctx: JobContext) -> tuple[JobFamily, str]:
        """Classify job family from context."""
        # If already set from extraction, use it
        if ctx.job_family != JobFamily.OTHER:
            return ctx.job_family, f"From extraction: {ctx.job_family.value}"

        # Otherwise infer from title and skills
        title = ctx.normalized_title or ctx.title
        title_lower = title.lower()

        # Title-based classification
        if any(kw in title_lower for kw in ["backend", "back end", "server", "api", "microservice"]):
            return JobFamily.BACKEND_ENGINEERING, "Title contains backend keywords"
        if any(kw in title_lower for kw in ["frontend", "front end", "ui", "ux", "react", "vue", "angular"]):
            return JobFamily.FRONTEND_ENGINEERING, "Title contains frontend keywords"
        if any(kw in title_lower for kw in ["full stack", "fullstack", "full-stack"]):
            return JobFamily.FULL_STACK_ENGINEERING, "Title contains full stack"
        if any(kw in title_lower for kw in ["ai engineer", "ml engineer", "machine learning", "llm", "generative ai"]):
            return JobFamily.AI_ENGINEERING, "Title contains AI/ML keywords"
        if any(kw in title_lower for kw in ["data engineer", "etl", "data pipeline", "spark", "kafka"]):
            return JobFamily.DATA_ENGINEERING, "Title contains data engineering keywords"
        if any(kw in title_lower for kw in ["devops", "sre", "site reliability", "platform engineer"]):
            return JobFamily.DEVOPS_SRE, "Title contains DevOps/SRE keywords"
        if any(kw in title_lower for kw in ["cloud", "aws", "azure", "gcp", "infrastructure"]):
            return JobFamily.CLOUD_ENGINEERING, "Title contains cloud keywords"
        if any(kw in title_lower for kw in ["security", "appsec", "devsecops", "penetration"]):
            return JobFamily.SECURITY_ENGINEERING, "Title contains security keywords"
        if any(kw in title_lower for kw in ["mobile", "ios", "android", "flutter", "react native"]):
            return JobFamily.MOBILE_DEVELOPMENT, "Title contains mobile keywords"
        if any(kw in title_lower for kw in ["qa", "test engineer", "sdet", "quality assurance"]):
            return JobFamily.QA_TESTING, "Title contains QA keywords"
        if any(kw in title_lower for kw in ["data scientist", "data science", "ml research", "nlp", "computer vision"]):
            return JobFamily.DATA_SCIENCE, "Title contains data science keywords"
        if any(kw in title_lower for kw in ["engineering manager", "tech lead", "engineering lead", "director of engineering"]):
            return JobFamily.ENGINEERING_MANAGEMENT, "Title contains management keywords"

        # Skill-based classification
        all_skills = set()
        for skill in ctx.technical.all_skills():
            all_skills.add(skill.name.lower())

        backend_skills = {"python", "java", "go", "node.js", "spring", "django", "fastapi", "express", "postgresql", "mysql", "mongodb", "redis", "kafka", "rabbitmq", "grpc", "graphql", "rest"}
        frontend_skills = {"react", "vue", "angular", "typescript", "javascript", "html", "css", "svelte", "next.js", "redux", "webpack"}
        devops_skills = {"kubernetes", "docker", "terraform", "ansible", "aws", "azure", "gcp", "ci/cd", "jenkins", "github actions", "gitlab ci", "helm", "istio", "prometheus", "grafana"}

        backend_score = len(all_skills & backend_skills)
        frontend_score = len(all_skills & frontend_skills)
        devops_score = len(all_skills & devops_skills)

        if backend_score >= 3 and frontend_score >= 2:
            return JobFamily.FULL_STACK_ENGINEERING, f"Skill mix: backend={backend_score}, frontend={frontend_score}"
        elif backend_score >= frontend_score and backend_score >= devops_score and backend_score > 0:
            return JobFamily.BACKEND_ENGINEERING, f"Backend skills dominant: {backend_score}"
        elif frontend_score > 0:
            return JobFamily.FRONTEND_ENGINEERING, f"Frontend skills dominant: {frontend_score}"
        elif devops_score > 0:
            return JobFamily.DEVOPS_SRE, f"DevOps skills dominant: {devops_score}"

        return JobFamily.SOFTWARE_ENGINEERING, "Default: software engineering (generic)"

    def _extract_specialization(self, ctx: JobContext) -> str:
        """Extract technical specialization from skills."""
        skills = [s.name for s in ctx.technical.required_skills()]
        if not skills:
            skills = [s.name for s in ctx.technical.preferred_skills()]

        if not skills:
            return "Not specified"

        # Group by category
        categories = {}
        for skill in ctx.technical.all_skills():
            cat = self._skill_category(skill.name)
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(skill.name)

        # Find dominant category
        if categories:
            dominant = max(categories.items(), key=lambda x: len(x[1]))
            return f"{dominant[0]}: {', '.join(dominant[1][:5])}"

        return ", ".join(skills[:5])

    def _skill_category(self, skill: str) -> str:
        """Categorize a skill."""
        skill_lower = skill.lower()
        if skill_lower in {"python", "java", "go", "rust", "c++", "c#", "javascript", "typescript", "ruby", "php"}:
            return "Languages"
        if skill_lower in {"react", "vue", "angular", "svelte", "next.js", "html", "css", "redux"}:
            return "Frontend"
        if skill_lower in {"django", "flask", "fastapi", "spring", "express", "node.js", "gin", "rails"}:
            return "Backend"
        if skill_lower in {"postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "dynamodb"}:
            return "Databases"
        if skill_lower in {"aws", "azure", "gcp", "cloudflare", "vercel"}:
            return "Cloud"
        if skill_lower in {"kubernetes", "docker", "terraform", "ansible", "helm", "istio"}:
            return "Infrastructure"
        if skill_lower in {"ci/cd", "jenkins", "github actions", "gitlab ci", "argocd"}:
            return "DevOps"
        return "Other"

    def _classify_seniority(self, ctx: JobContext) -> tuple[SeniorityLevel, str]:
        """Classify seniority level."""
        # Use explicit if available
        if ctx.seniority != SeniorityLevel.UNKNOWN:
            return ctx.seniority, f"From extraction: {ctx.seniority.value}"

        # Infer from experience years
        if ctx.experience.minimum_years is not None:
            years = ctx.experience.minimum_years
            if years == 0:
                return SeniorityLevel.ENTRY, "0 years minimum"
            elif years <= 1:
                return SeniorityLevel.JUNIOR, f"{years} year minimum"
            elif years <= 3:
                return SeniorityLevel.MID, f"{years} years minimum"
            elif years <= 5:
                return SeniorityLevel.SENIOR, f"{years} years minimum"
            elif years <= 8:
                return SeniorityLevel.STAFF, f"{years} years minimum"
            else:
                return SeniorityLevel.PRINCIPAL, f"{years} years minimum"

        # Infer from title
        title = (ctx.normalized_title or ctx.title).lower()
        if any(kw in title for kw in ["principal", "architect"]):
            return SeniorityLevel.PRINCIPAL, "Title contains principal/architect"
        if any(kw in title for kw in ["staff"]):
            return SeniorityLevel.STAFF, "Title contains staff"
        if any(kw in title for kw in ["senior", "sr.", "lead"]):
            return SeniorityLevel.SENIOR, "Title contains senior/lead"
        if any(kw in title for kw in ["junior", "jr.", "entry"]):
            return SeniorityLevel.JUNIOR, "Title contains junior/entry"
        if any(kw in title for kw in ["manager", "director", "vp", "vice president"]):
            return SeniorityLevel.MANAGER, "Title contains management"

        return SeniorityLevel.MID, "Default: mid-level"

    def _extract_domain(self, ctx: JobContext) -> str:
        """Extract business domain from description."""
        text = (ctx.description + " " + ctx.company.description).lower()

        domains = {
            "fintech": ["fintech", "financial", "banking", "payments", "trading", "crypto", "blockchain"],
            "healthtech": ["health", "medical", "clinical", "patient", "hipaa", "pharma", "biotech"],
            "edtech": ["education", "learning", "course", "student", "university", "school"],
            "ecommerce": ["ecommerce", "e-commerce", "retail", "marketplace", "shopping", "merchant"],
            "saas": ["saas", "b2b", "software", "platform", "api", "subscription"],
            "ai/ml": ["ai", "machine learning", "ml", "llm", "nlp", "computer vision", "deep learning"],
            "cybersecurity": ["security", "cyber", "encryption", "authentication", "authorization", "vulnerability"],
            "devtools": ["developer", "devtools", "ide", "cli", "api", "sdk", "framework", "library"],
            "gaming": ["gaming", "game", "unreal", "unity", "multiplayer", "esports"],
            "logistics": ["logistics", "supply chain", "shipping", "warehouse", "fleet", "delivery"],
        }

        for domain, keywords in domains.items():
            if any(kw in text for kw in keywords):
                return domain

        return "general"

    def _format_experience_level(self, ctx: JobContext) -> str:
        """Format experience level as string."""
        parts = []
        if ctx.experience.minimum_years is not None:
            parts.append(f"min {ctx.experience.minimum_years} years")
        if ctx.experience.maximum_years is not None:
            parts.append(f"max {ctx.experience.maximum_years} years")
        if ctx.experience.required_professional_experience:
            parts.append(ctx.experience.required_professional_experience[:100])
        return "; ".join(parts) if parts else "Not specified"

    def _assess_technical_level(self, ctx: JobContext) -> str:
        """Assess technical skill level required."""
        required_count = len(ctx.technical.required_skills())
        total_count = len(ctx.technical.all_skills())

        if required_count >= 10:
            return "Expert - many required skills"
        elif required_count >= 5:
            return "Advanced - multiple required skills"
        elif required_count >= 2:
            return "Intermediate - some required skills"
        elif total_count > 0:
            return "Entry - few required skills"
        return "Not specified"

    def _extract_geo_restrictions(self, ctx: JobContext) -> str:
        """Extract geographic hiring restrictions."""
        restrictions = []

        if ctx.location.country and ctx.location.country != "US":
            restrictions.append(f"Country: {ctx.location.country}")

        if ctx.location.remote_eligibility != RemoteEligibility.NOT_DISCLOSED:
            restrictions.append(f"Remote eligibility: {ctx.location.remote_eligibility.value}")

        if ctx.location.remote_geographic_scope:
            restrictions.append(f"Remote scope: {ctx.location.remote_geographic_scope}")

        if ctx.location.timezone_requirements:
            restrictions.append(f"Timezone: {ctx.location.timezone_requirements}")

        if ctx.legal.geographic_hiring_restrictions:
            restrictions.append(ctx.legal.geographic_hiring_restrictions)

        return "; ".join(restrictions) if restrictions else ""

    def _extract_eligibility_restrictions(self, ctx: JobContext) -> str:
        """Extract work eligibility restrictions."""
        restrictions = []

        if ctx.legal.sponsorship_status != SponsorshipStatus.UNKNOWN:
            restrictions.append(f"Sponsorship: {ctx.legal.sponsorship_status.value}")

        if ctx.legal.sponsorship_details:
            restrictions.append(ctx.legal.sponsorship_details[:200])

        if ctx.legal.work_authorization_requirements:
            auths = [a.value for a in ctx.legal.work_authorization_requirements]
            restrictions.append(f"Auth required: {', '.join(auths)}")

        if ctx.legal.citizenship_restrictions:
            restrictions.append(f"Citizenship: {ctx.legal.citizenship_restrictions}")

        if ctx.legal.residency_restrictions:
            restrictions.append(f"Residency: {ctx.legal.residency_restrictions}")

        if ctx.legal.visa_transfer_requirements:
            restrictions.append(f"Visa transfer: {ctx.legal.visa_transfer_requirements}")

        if ctx.legal.export_control_restrictions:
            restrictions.append(f"Export control: {ctx.legal.export_control_restrictions}")

        return "; ".join(restrictions) if restrictions else ""

    def _categorize_skills(self, ctx: JobContext) -> dict[str, list[str]]:
        """Categorize skills into required vs preferred."""
        required = [s.name for s in ctx.technical.required_skills()]
        preferred = [s.name for s in ctx.technical.preferred_skills()]

        # Also check experience.relevant_technologies
        for tech in ctx.experience.relevant_technologies:
            if tech not in required and tech not in preferred:
                required.append(tech)

        return {
            "required": required,
            "preferred": preferred,
        }

    def _identify_disqualifiers(self, ctx: JobContext) -> list[str]:
        """Identify potential disqualifiers for a GENERIC candidate.

        Note: This identifies structural disqualifiers (fraud, placeholder, etc.)
        Candidate-specific disqualifiers require a candidate profile.
        """
        disqualifiers = []

        # The fraud flags live on JobClassification and are computed after
        # this method runs, so detect them here instead of reading
        # attributes JobContext does not have (AttributeError on every
        # live job, observed 2026-11-28).
        if self._detect_test_job(ctx):
            disqualifiers.append("Job appears to be a test/fake posting")

        if self._detect_placeholder(ctx):
            disqualifiers.append("Job appears to be a placeholder/evergreen requisition")

        suspicious = self._detect_suspicious_indicators(ctx)
        if suspicious:
            disqualifiers.extend(suspicious)

        return disqualifiers

    def _identify_missing_info(self, ctx: JobContext) -> list[str]:
        """Identify missing information that affects decision quality."""
        missing = []

        if not ctx.title:
            missing.append("Job title")
        if not ctx.company.name:
            missing.append("Company name")
        if not ctx.description:
            missing.append("Job description")
        if ctx.location.work_mode == WorkMode.UNKNOWN:
            missing.append("Work mode (remote/hybrid/onsite)")
        if ctx.employment_type == EmploymentType.UNKNOWN:
            missing.append("Employment type")
        if ctx.seniority == SeniorityLevel.UNKNOWN:
            missing.append("Seniority level")
        if ctx.job_family == JobFamily.OTHER:
            missing.append("Job family/technical area")
        if not ctx.technical.required_skills():
            missing.append("Required technical skills")
        if ctx.experience.minimum_years is None:
            missing.append("Years of experience requirement")
        if ctx.legal.sponsorship_status == SponsorshipStatus.UNKNOWN:
            missing.append("Visa sponsorship status")
        if ctx.compensation.minimum_salary is None:
            missing.append("Salary range")

        return missing

    def _detect_test_job(self, ctx: JobContext) -> bool:
        """Detect if job appears to be a test/fake posting."""
        indicators = 0
        text = (ctx.title + " " + ctx.description + " " + ctx.company.description).lower()

        test_patterns = [
            "test job", "sample job", "dummy job", "fake job",
            "lorem ipsum", "placeholder", "example job",
            "do not apply", "this is a test", "testing only",
        ]

        for pattern in test_patterns:
            if pattern in text:
                indicators += 1

        # Very short description
        if len(ctx.description) < 100:
            indicators += 1

        # Generic company name
        if ctx.company.name.lower() in ["test company", "sample company", "example inc", "acme corp"]:
            indicators += 1

        return indicators >= 2

    def _detect_placeholder(self, ctx: JobContext) -> bool:
        """Detect if job is a placeholder/evergreen requisition."""
        indicators = 0
        text = (ctx.title + " " + ctx.description).lower()

        placeholder_patterns = [
            "evergreen", "pipeline", "future opening", "talent pool",
            "general application", "register interest", "future opportunities",
            "we're always hiring", "ongoing recruitment",
        ]

        for pattern in placeholder_patterns:
            if pattern in text:
                indicators += 1

        return indicators >= 1

    def _detect_suspicious_indicators(self, ctx: JobContext) -> list[str]:
        """Detect suspicious indicators in job posting."""
        indicators = []
        text = (ctx.title + " " + ctx.description + " " + ctx.company.description).lower()

        # Too good to be true
        if ctx.compensation.minimum_salary and ctx.compensation.minimum_salary > 500000:
            indicators.append("Unusually high salary")

        # Vague description
        if len(ctx.description) < 200 and ctx.description:
            indicators.append("Very brief description")

        # No company info
        if not ctx.company.description and not ctx.company.website:
            indicators.append("No company information")

        # Urgency pressure
        urgency_words = ["immediate", "urgent", "asap", "start today", "hire now"]
        if any(w in text for w in urgency_words):
            indicators.append("High urgency language")

        # Request for money/payment
        payment_words = ["pay for", "payment required", "training fee", "equipment fee", "deposit"]
        if any(w in text for w in payment_words):
            indicators.append("Requests payment from candidate")

        # Personal info requests
        personal_words = ["ssn", "social security", "bank account", "passport copy", "driver's license"]
        if any(w in text for w in personal_words):
            indicators.append("Requests sensitive personal info")

        return indicators

    def _calculate_classification_confidence(
        self,
        ctx: JobContext,
        classification: JobClassification,
    ) -> float:
        """Calculate overall classification confidence."""
        factors = []

        # Job family confidence
        if ctx.job_family != JobFamily.OTHER:
            factors.append(0.9)
        elif classification.job_family != JobFamily.OTHER:
            factors.append(0.6)
        else:
            factors.append(0.3)

        # Seniority confidence
        if ctx.seniority != SeniorityLevel.UNKNOWN:
            factors.append(0.9)
        else:
            factors.append(0.5)

        # Skills confidence
        if ctx.technical.required_skills():
            factors.append(0.8)
        else:
            factors.append(0.4)

        # Location confidence
        if ctx.location.work_mode != WorkMode.UNKNOWN:
            factors.append(0.8)
        else:
            factors.append(0.4)

        # Completeness bonus
        if ctx.completeness == "complete":
            factors.append(0.9)
        elif ctx.completeness == "partial":
            factors.append(0.7)
        else:
            factors.append(0.4)

        return sum(factors) / len(factors) if factors else 0.0


# ============================================================
# Candidate Compatibility Assessment (SEPARATE CLASS)
# ============================================================

@dataclass
class CompatibilityResult:
    """Result of candidate-job compatibility assessment."""
    role_relevance_score: Optional[float]
    seniority_relevance_score: Optional[float]
    employment_type_compatible: Optional[bool]
    location_compatible: Optional[bool]
    country_eligibility: str
    potential_disqualifiers: list[str]
    missing_information: list[str]
    warnings: list[str]
    overall_confidence: float
    reasoning: dict[str, str]


class CandidateJobCompatibility:
    """Assesses candidate-job compatibility using JobClassification and CandidateProfile.

    This is a SEPARATE operation from job classification.
    Requires both JobClassification and CandidateProfile.
    """

    def __init__(self, candidate_profile: Any):
        """Initialize with candidate profile.

        Args:
            candidate_profile: CandidateProfile object with identity, skills, experience, etc.
        """
        self.candidate_profile = candidate_profile

        self.candidate_skills = {
            skill.name.strip().lower()
            for skill in (getattr(candidate_profile, "skills", None) or [])
            if getattr(skill, "name", None)
        }

        experience_months = candidate_profile.get_total_professional_experience_months()
        self.candidate_experience_years = (
            experience_months / 12 if experience_months is not None else None
        )
        self.candidate_seniority = self._infer_candidate_seniority()

        self.candidate_work_authorizations = {
            str(authorization.country).strip().lower(): authorization.authorization_status
            for authorization in (getattr(candidate_profile, "work_authorization", None) or [])
            if getattr(authorization, "country", None)
        }
        self.candidate_preferences = getattr(candidate_profile, "preferences", None)
        self.candidate_location = getattr(candidate_profile, "location", None)
        self.application_preferences = getattr(
            candidate_profile, "application_preferences", None
        )

    def _infer_candidate_seniority(self) -> SeniorityLevel:
        """Infer candidate seniority from experience."""
        years = self.candidate_experience_years
        if years is None:
            return SeniorityLevel.UNKNOWN
        if years == 0:
            return SeniorityLevel.ENTRY
        elif years <= 1:
            return SeniorityLevel.JUNIOR
        elif years <= 3:
            return SeniorityLevel.MID
        elif years <= 5:
            return SeniorityLevel.SENIOR
        elif years <= 8:
            return SeniorityLevel.STAFF
        else:
            return SeniorityLevel.PRINCIPAL

    def assess(self, job_classification: JobClassification, job_context: JobContext) -> CompatibilityResult:
        """Assess candidate compatibility with job."""
        reasoning = {}
        warnings = []
        disqualifiers = []
        missing_info = []

        # 1. Role Relevance
        role_relevance = self._calculate_role_relevance(job_classification, job_context)
        reasoning["role_relevance"] = f"{role_relevance:.2f}" if role_relevance is not None else "N/A"

        # 2. Seniority Relevance
        seniority_relevance = self._calculate_seniority_relevance(job_classification)
        reasoning["seniority_relevance"] = f"{seniority_relevance:.2f}" if seniority_relevance is not None else "N/A"

        # 3. Employment Type Compatibility
        emp_compat = self._check_employment_compatibility(job_context)
        reasoning["employment_type_compatible"] = str(emp_compat)

        # 4. Location Compatibility
        loc_compat = self._check_location_compatibility(job_context)
        reasoning["location_compatible"] = str(loc_compat)

        # 5. Country Eligibility
        country_elig = self._assess_country_eligibility(job_context)
        reasoning["country_eligibility"] = country_elig

        # 6. Disqualifiers
        disqualifiers = self._identify_disqualifiers(job_context)
        reasoning["disqualifiers"] = "; ".join(disqualifiers) if disqualifiers else "None"

        # 7. Missing Information
        missing = self._identify_missing_info(job_context)
        reasoning["missing_information"] = "; ".join(missing) if missing else "None"

        # Overall confidence
        confidence = self._calculate_confidence(job_classification, job_context)

        return CompatibilityResult(
            role_relevance_score=role_relevance,
            seniority_relevance_score=seniority_relevance,
            employment_type_compatible=emp_compat,
            location_compatible=loc_compat,
            country_eligibility=country_elig,
            potential_disqualifiers=disqualifiers,
            missing_information=missing,
            warnings=job_context.warnings.copy(),
            overall_confidence=confidence,
            reasoning=reasoning,
        )

    def _calculate_role_relevance(self, classification: JobClassification, job_context: JobContext) -> Optional[float]:
        """Calculate role relevance score (0-1)."""
        # This would use candidate's preferred families/skills
        # For now, return None to indicate not computed
        return None

    def _calculate_seniority_relevance(self, classification: JobClassification) -> Optional[float]:
        """Calculate seniority relevance score."""
        candidate_seniority = self.candidate_seniority
        job_seniority = classification.seniority

        if job_seniority == SeniorityLevel.UNKNOWN:
            return None

        seniority_order = [
            SeniorityLevel.INTERNSHIP,
            SeniorityLevel.ENTRY,
            SeniorityLevel.JUNIOR,
            SeniorityLevel.MID,
            SeniorityLevel.SENIOR,
            SeniorityLevel.STAFF,
            SeniorityLevel.PRINCIPAL,
            SeniorityLevel.LEAD,
            SeniorityLevel.MANAGER,
            SeniorityLevel.DIRECTOR,
            SeniorityLevel.VP,
            SeniorityLevel.C_LEVEL,
        ]

        try:
            candidate_idx = seniority_order.index(candidate_seniority)
            job_idx = seniority_order.index(job_seniority)

            diff = abs(candidate_idx - job_idx)
            if diff == 0:
                return 1.0
            elif diff == 1:
                return 0.8
            elif diff == 2:
                return 0.5
            else:
                return 0.2
        except ValueError:
            return 0.5

    def _check_employment_compatibility(self, job_context: JobContext) -> Optional[bool]:
        """Check if employment type is compatible."""
        preferred = self.candidate_preferences.employment_types or ["full_time"]
        return job_context.employment_type.value in preferred

    def _check_location_compatibility(self, job_context: JobContext) -> Optional[bool]:
        """Check location compatibility without assuming remote means worldwide."""
        preferences = self.candidate_preferences
        if preferences is None:
            return None

        preferred_locations = {
            str(value).strip().lower()
            for value in (getattr(preferences, "preferred_locations", None) or [])
        }
        candidate_country = getattr(self.candidate_location, "current_country", None)
        job_country = getattr(job_context.location, "country", None)

        if job_country and str(job_country).strip().lower() in preferred_locations:
            return True

        if job_context.work_mode == WorkMode.ONSITE:
            if not candidate_country or not job_country:
                return None
            return str(candidate_country).strip().lower() == str(job_country).strip().lower()

        if job_context.work_mode == WorkMode.REMOTE:
            remote_preference = getattr(preferences, "remote_preference", None)
            remote_preference = str(getattr(remote_preference, "value", remote_preference)).lower()
            if remote_preference == "onsite":
                return False

            eligibility = getattr(job_context.location, "remote_eligibility", None)
            eligibility = str(getattr(eligibility, "value", eligibility)).lower()

            if eligibility in {"worldwide", "anywhere"}:
                return True
            if eligibility in {"same_country", "same-country"}:
                if not candidate_country or not job_country:
                    return None
                return str(candidate_country).strip().lower() == str(job_country).strip().lower()
            return None

        if job_context.work_mode == WorkMode.HYBRID:
            if not candidate_country or not job_country:
                return None
            return str(candidate_country).strip().lower() == str(job_country).strip().lower()

        return None

    def _assess_country_eligibility(self, job_context: JobContext) -> str:
        """Assess work eligibility using explicit job and candidate records."""
        job_country = getattr(job_context.location, "country", None)
        if not job_country:
            return "Eligibility unknown - job country not specified"

        country_key = str(job_country).strip().lower()
        authorization_status = self.candidate_work_authorizations.get(country_key)
        authorization_value = getattr(
            authorization_status,
            "value",
            authorization_status,
        )
        authorization_value = (
            str(authorization_value).strip().lower()
            if authorization_value is not None
            else None
        )

        if authorization_value == "authorized":
            return f"Authorized to work in {job_country}"

        if authorization_value == "requires_sponsorship":
            if job_context.legal.sponsorship_status == SponsorshipStatus.EXPLICITLY_AVAILABLE:
                return f"Sponsorship explicitly available for {job_country}"
            if job_context.legal.sponsorship_status == SponsorshipStatus.CASE_BY_CASE:
                return f"Sponsorship is case-by-case for {job_country}"
            if job_context.legal.sponsorship_status == SponsorshipStatus.EXPLICITLY_UNAVAILABLE:
                return "Requires sponsorship; job explicitly does not offer it"
            return f"Requires sponsorship; availability unknown for {job_country}"

        if job_context.legal.sponsorship_status == SponsorshipStatus.EXPLICITLY_AVAILABLE:
            return "Sponsorship explicitly available; candidate eligibility still needs verification"
        if job_context.legal.sponsorship_status == SponsorshipStatus.EXPLICITLY_UNAVAILABLE:
            return "Sponsorship explicitly unavailable; candidate authorization needs verification"
        if job_context.legal.sponsorship_status == SponsorshipStatus.CASE_BY_CASE:
            return "Sponsorship is case-by-case"

        return "Eligibility unknown - check work authorization and sponsorship"

    def _identify_disqualifiers(self, job_context: JobContext) -> list[str]:
        """Identify explicit candidate/job conflicts; unknown facts are not disqualifiers."""
        disqualifiers: list[str] = []

        requires_sponsorship = getattr(
            self.application_preferences, "requires_sponsorship", None
        )
        if (
            requires_sponsorship is True
            and job_context.legal.sponsorship_status
            == SponsorshipStatus.EXPLICITLY_UNAVAILABLE
        ):
            disqualifiers.append(
                "Candidate requires sponsorship but the job explicitly does not offer it"
            )

        if (
            WorkAuthorizationRequirement.CITIZENSHIP_REQUIRED
            in job_context.legal.work_authorization_requirements
        ):
            disqualifiers.append(
                "Citizenship requirement present - candidate eligibility must be verified"
            )

        if (
            WorkAuthorizationRequirement.PERMANENT_RESIDENCY_REQUIRED
            in job_context.legal.work_authorization_requirements
        ):
            disqualifiers.append(
                "Permanent residency requirement present - candidate eligibility must be verified"
            )

        minimum_years = job_context.experience.minimum_years
        if (
            minimum_years is not None
            and self.candidate_experience_years is not None
            and minimum_years > self.candidate_experience_years + 3
        ):
            disqualifiers.append(
                f"Job requires {minimum_years} years; recorded candidate professional experience "
                f"is {self.candidate_experience_years:.1f} years"
            )

        if job_context.work_mode == WorkMode.ONSITE and self.candidate_location is not None:
            candidate_country = getattr(self.candidate_location, "current_country", None)
            job_country = getattr(job_context.location, "country", None)
            willing_to_relocate = getattr(self.candidate_location, "willing_to_relocate", None)
            if (
                candidate_country and job_country
                and str(candidate_country).strip().lower() != str(job_country).strip().lower()
                and willing_to_relocate is False
            ):
                disqualifiers.append(
                    f"Onsite role is in {job_country}; candidate is not willing to relocate"
                )

        required_skills = {
            skill.name.strip().lower()
            for skill in job_context.technical.required_skills()
            if getattr(skill, "name", None)
        }
        missing_critical = required_skills - self.candidate_skills
        if len(missing_critical) > 5:
            disqualifiers.append(f"Missing {len(missing_critical)} required skills")

        return disqualifiers

    def _identify_missing_info(self, job_context: JobContext) -> list[str]:
        """Identify missing information that affects decision quality."""
        missing = []

        if not job_context.title:
            missing.append("Job title")
        if not job_context.company.name:
            missing.append("Company name")
        if not job_context.description:
            missing.append("Job description")
        if job_context.location.work_mode == WorkMode.UNKNOWN:
            missing.append("Work mode (remote/hybrid/onsite)")
        if job_context.employment_type == EmploymentType.UNKNOWN:
            missing.append("Employment type")
        if job_context.seniority == SeniorityLevel.UNKNOWN:
            missing.append("Seniority level")
        if job_context.job_family == JobFamily.OTHER:
            missing.append("Job family/technical area")
        if not job_context.technical.required_skills():
            missing.append("Required technical skills")
        if job_context.experience.minimum_years is None:
            missing.append("Years of experience requirement")
        if job_context.legal.sponsorship_status == SponsorshipStatus.UNKNOWN:
            missing.append("Visa sponsorship status")
        if job_context.compensation.minimum_salary is None:
            missing.append("Salary range")

        return missing

    def _calculate_confidence(self, classification: JobClassification, job_context: JobContext) -> float:
        """Calculate overall compatibility confidence."""
        factors = []

        if job_context.completeness == "complete":
            factors.append(0.9)
        elif job_context.completeness == "partial":
            factors.append(0.7)
        else:
            factors.append(0.4)

        # Candidate profile completeness is not inferred or hardcoded here.

        return sum(factors) / len(factors) if factors else 0.0


def classify_job(
    job_context: JobContext, candidate_profile: Any = None
) -> ClassificationResult:
    """Classify job attributes only. candidate_profile is accepted for call compatibility."""
    classifier = JobClassifier()
    return classifier.classify(job_context)


def assess_candidate_compatibility(
    job_classification: JobClassification,
    job_context: JobContext,
    candidate_profile: Any,
) -> CompatibilityResult:
    """Convenience function to assess candidate-job compatibility."""
    assessor = CandidateJobCompatibility(candidate_profile)
    return assessor.assess(job_classification, job_context)
