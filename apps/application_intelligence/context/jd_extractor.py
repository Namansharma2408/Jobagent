"""Job Description Extractor - orchestrates deterministic + LLM extraction.

This module coordinates the extraction pipeline:
1. Deterministic extraction (regex-based, fast, high precision)
2. LLM extraction (for complex/ambiguous fields)
3. Normalization and validation
4. Evidence aggregation
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from apps.application_intelligence.context.parser import (
    extract_all_deterministic,
    merge_facts_into_bundles,
    ExtractedFact,
)
from apps.application_intelligence.context.schemas import (
    JobContext,
    JobLocation,
    ExperienceRequirements,
    TechnicalRequirements,
    SkillRequirement,
    EducationRequirements,
    LegalEligibility,
    Compensation,
    WorkMode,
    EmploymentType,
    SeniorityLevel,
    JobFamily,
    SponsorshipStatus,
    WorkAuthorizationRequirement,
    ExtractionMethod,
    EvidenceBundle as SchemaEvidenceBundle,
    ExtractedFact as SchemaExtractedFact,
    EvidenceQuality,
)
from apps.application_intelligence.context.evidence import (
    EvidenceBundle as EvidenceEvidenceBundle,
)

logger = logging.getLogger(__name__)


def _convert_evidence_bundle(bundle: EvidenceEvidenceBundle) -> SchemaEvidenceBundle:
    """Convert evidence bundle from evidence module to schemas module."""
    new_bundle = SchemaEvidenceBundle()
    for fact in bundle.facts:
        new_bundle.add_fact(SchemaExtractedFact(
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
        ))
    return new_bundle


@dataclass
class ExtractionResult:
    """Result of JD extraction with all evidence."""
    job_context: JobContext
    evidence_bundles: dict[str, SchemaEvidenceBundle]
    deterministic_facts: dict[str, list[ExtractedFact]]
    llm_facts: dict[str, list[ExtractedFact]] | None = None
    warnings: list[str] = None


class JDExporter:
    """Orchestrates JD extraction from raw text to structured JobContext."""

    def __init__(
        self,
        ollama_model: str = "qwen3.5:9b",
        ollama_base_url: str = "http://127.0.0.1:11434",
        ollama_timeout: float = 120.0,
        enable_llm: bool = False,
    ):
        self.ollama_model = ollama_model
        self.ollama_base_url = ollama_base_url
        self.ollama_timeout = ollama_timeout
        self.enable_llm = enable_llm
        self._ollama_client = None

    def _get_ollama_client(self):
        """Lazy-load Ollama client."""
        if self._ollama_client is None and self.enable_llm:
            try:
                from apps.knowledge.resolution.ollama import OllamaQuestionResolver
                self._ollama_client = OllamaQuestionResolver(
                    model=self.ollama_model,
                    base_url=self.ollama_base_url,
                    timeout=self.ollama_timeout,
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Ollama client: {e}")
                self.enable_llm = False
        return self._ollama_client

    def extract(
        self,
        raw_text: str,
        source_url: str = "",
        job_id: str = "",
        title: str = "",
        company_name: str = "",
    ) -> ExtractionResult:
        """Extract structured job context from raw JD text."""

        # Step 1: Deterministic extraction (always runs)
        logger.info("Running deterministic extraction...")
        deterministic_facts = extract_all_deterministic(raw_text, source_url)

        # Step 2: Convert to evidence bundles
        evidence_bundles = merge_facts_into_bundles(deterministic_facts)

        # Step 3: Build initial JobContext from deterministic evidence
        job_context = self._build_context_from_evidence(
            raw_text=raw_text,
            evidence_bundles=evidence_bundles,
            job_id=job_id,
            source_url=source_url,
            title=title,
            company_name=company_name,
            extraction_method=ExtractionMethod.DETERMINISTIC,
        )

        # Step 4: LLM extraction for gaps (if enabled)
        llm_facts = None
        if self.enable_llm:
            logger.info("Running LLM extraction for gaps...")
            llm_facts = self._run_llm_extraction(raw_text, job_context, evidence_bundles)
            if llm_facts:
                # Merge LLM facts into evidence bundles
                self._merge_llm_facts(evidence_bundles, llm_facts)
                # Rebuild context with merged evidence
                job_context = self._build_context_from_evidence(
                    raw_text=raw_text,
                    evidence_bundles=evidence_bundles,
                    job_id=job_id,
                    source_url=source_url,
                    title=title,
                    company_name=company_name,
                    extraction_method=ExtractionMethod.HYBRID,
                )

        # Step 5: Final validation and completeness check
        warnings = self._validate_completeness(job_context, evidence_bundles)
        job_context.warnings.extend(warnings)

        return ExtractionResult(
            job_context=job_context,
            evidence_bundles=evidence_bundles,
            deterministic_facts=deterministic_facts,
            llm_facts=llm_facts,
            warnings=warnings,
        )

    def _build_context_from_evidence(
        self,
        raw_text: str,
        evidence_bundles: dict[str, SchemaEvidenceBundle],
        job_id: str,
        source_url: str,
        title: str,
        company_name: str,
        extraction_method: ExtractionMethod,
    ) -> JobContext:
        """Build JobContext from evidence bundles."""

        # Convert evidence bundles to schema format
        schema_evidence_bundles = {}
        for key, bundle in evidence_bundles.items():
            schema_evidence_bundles[key] = _convert_evidence_bundle(bundle)

        ctx = JobContext(
            job_id=job_id,
            job_url=source_url,
            source_board="",  # Will be set by caller
            raw_description=raw_text,
            extraction_method=extraction_method,
            title=title,
        )

        # Company info
        if "sections" in schema_evidence_bundles:
            for fact in schema_evidence_bundles["sections"].facts:
                if fact.field_name == "section_text" and fact.source_section:
                    section_name = fact.source_section.lower()
                    if "company" in section_name or "about us" in section_name:
                        ctx.company.description = fact.value
                        ctx.company.evidence.add_fact(SchemaExtractedFact(
                            field_name="description",
                            value=fact.value,
                            source_text=fact.source_text[:500],
                            source_section=fact.source_section,
                            extraction_method=ExtractionMethod.DETERMINISTIC,
                            confidence=fact.confidence,
                            quality=EvidenceQuality.EXPLICIT,
                            is_explicit=True,
                        ))

        # Use explicit company name if provided, else try to extract
        if company_name:
            ctx.company.name = company_name
            ctx.company.evidence.add_fact(SchemaExtractedFact(
                field_name="name",
                value=company_name,
                source_text=company_name,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.95,
                quality=EvidenceQuality.EXPLICIT,
                is_explicit=True,
            ))

        # Location
        if "location" in schema_evidence_bundles and schema_evidence_bundles["location"].facts:
            loc_fact = schema_evidence_bundles["location"].facts[0]
            if isinstance(loc_fact.value, dict):
                ctx.location = JobLocation(
                    city=loc_fact.value.get("city", ""),
                    state_region=loc_fact.value.get("state", ""),
                    country=loc_fact.value.get("country", "US"),
                    evidence=schema_evidence_bundles["location"],
                )

        # Work mode
        if "work_mode" in evidence_bundles and evidence_bundles["work_mode"].facts:
            mode_fact = evidence_bundles["work_mode"].facts[0]
            if mode_fact.value in ("remote", "hybrid", "onsite"):
                ctx.work_mode = WorkMode(mode_fact.value)
                ctx.location.work_mode = WorkMode(mode_fact.value)

        # Experience
        if "experience" in schema_evidence_bundles and schema_evidence_bundles["experience"].facts:
            exp_bundle = schema_evidence_bundles["experience"]
            summary_fact = next((f for f in exp_bundle.facts if f.field_name == "experience_summary"), None)
            if summary_fact and isinstance(summary_fact.value, dict):
                ctx.experience = ExperienceRequirements(
                    minimum_years=summary_fact.value.get("min_years"),
                    maximum_years=summary_fact.value.get("max_years"),
                    evidence=exp_bundle,
                )

        # Employment type
        if "employment_type" in schema_evidence_bundles and schema_evidence_bundles["employment_type"].facts:
            emp_fact = schema_evidence_bundles["employment_type"].facts[0]
            if emp_fact.value in EmploymentType.__members__.values():
                ctx.employment_type = EmploymentType(emp_fact.value)

        # Seniority
        if "seniority" in schema_evidence_bundles and schema_evidence_bundles["seniority"].facts:
            summary_fact = next((f for f in schema_evidence_bundles["seniority"].facts if f.field_name == "seniority_summary"), None)
            if summary_fact and isinstance(summary_fact.value, dict):
                level = summary_fact.value.get("level")
                if level and level in SeniorityLevel.__members__:
                    ctx.seniority = SeniorityLevel(level)

        # Job family
        if "job_family" in schema_evidence_bundles and schema_evidence_bundles["job_family"].facts:
            summary_fact = next((f for f in schema_evidence_bundles["job_family"].facts if f.field_name == "job_family_summary"), None)
            if summary_fact and isinstance(summary_fact.value, dict):
                family = summary_fact.value.get("family")
                if family and family in JobFamily.__members__:
                    ctx.job_family = JobFamily(family)

        # Skills
        if "skills" in schema_evidence_bundles and schema_evidence_bundles["skills"].facts:
            summary_fact = next((f for f in schema_evidence_bundles["skills"].facts if f.field_name == "skills_summary"), None)
            if summary_fact and isinstance(summary_fact.value, dict):
                tech_req = TechnicalRequirements()
                for skill_name, skill_info in summary_fact.value.items():
                    skill_req = SkillRequirement(
                        name=skill_name,
                        required=True,  # Assume required unless LLM says otherwise
                        evidence=SchemaEvidenceBundle(),
                    )
                    skill_req.evidence.add_fact(SchemaExtractedFact(
                        field_name="skill",
                        value={"name": skill_name, "category": skill_info.get("category")},
                        source_text=skill_name,
                        extraction_method=ExtractionMethod.DETERMINISTIC,
                        confidence=0.8,
                        quality=EvidenceQuality.EXPLICIT,
                        is_explicit=True,
                    ))
                    category = skill_info.get("category", "other_domain_skills")
                    if hasattr(tech_req, category):
                        getattr(tech_req, category).append(skill_req)
                ctx.technical = tech_req

        # Education
        if "education" in schema_evidence_bundles and schema_evidence_bundles["education"].facts:
            edu_bundle = schema_evidence_bundles["education"]
            min_fact = next((f for f in edu_bundle.facts if f.field_name == "education_minimum"), None)
            ctx.education = EducationRequirements(
                minimum_qualification=min_fact.value if min_fact else "",
                evidence=edu_bundle,
            )

        # Legal eligibility
        legal = LegalEligibility()
        if "sponsorship" in schema_evidence_bundles and schema_evidence_bundles["sponsorship"].facts:
            spon_fact = schema_evidence_bundles["sponsorship"].facts[0]
            if spon_fact.value in SponsorshipStatus.__members__:
                legal.sponsorship_status = SponsorshipStatus(spon_fact.value)

        if "work_authorization" in schema_evidence_bundles and schema_evidence_bundles["work_authorization"].facts:
            for auth_fact in schema_evidence_bundles["work_authorization"].facts:
                if auth_fact.value in WorkAuthorizationRequirement.__members__:
                    legal.work_authorization_requirements.append(WorkAuthorizationRequirement(auth_fact.value))

        ctx.legal = legal

        # Compensation
        if "salary" in schema_evidence_bundles and schema_evidence_bundles["salary"].facts:
            sal_fact = schema_evidence_bundles["salary"].facts[0]
            if isinstance(sal_fact.value, dict):
                if "min" in sal_fact.value and "max" in sal_fact.value:
                    ctx.compensation = Compensation(
                        minimum_salary=sal_fact.value["min"],
                        maximum_salary=sal_fact.value["max"],
                        currency=sal_fact.value.get("currency", "USD"),
                        evidence=schema_evidence_bundles["salary"],
                    )
                elif "value" in sal_fact.value:
                    ctx.compensation = Compensation(
                        minimum_salary=sal_fact.value["value"],
                        maximum_salary=sal_fact.value["value"],
                        currency=sal_fact.value.get("currency", "USD"),
                        evidence=schema_evidence_bundles["salary"],
                    )

        # Calculate extraction confidence
        explicit_count = sum(1 for b in schema_evidence_bundles.values() for f in b.facts if f.is_explicit)
        total_count = sum(len(b.facts) for b in schema_evidence_bundles.values())
        ctx.extraction_confidence = explicit_count / max(1, total_count) if total_count > 0 else 0.0

        # Determine completeness
        filled_fields = sum(1 for f in [
            ctx.title, ctx.company.name, ctx.description, ctx.location.city,
            ctx.experience.minimum_years, ctx.employment_type, ctx.seniority,
            ctx.job_family, ctx.technical.required_skills(), ctx.education.minimum_qualification,
            ctx.legal.sponsorship_status, ctx.compensation.minimum_salary,
        ] if f)
        total_fields = 12
        completeness_ratio = filled_fields / total_fields
        if completeness_ratio >= 0.75:
            ctx.completeness = "complete"
        elif completeness_ratio >= 0.4:
            ctx.completeness = "partial"
        else:
            ctx.completeness = "minimal"

        return ctx

    def _run_llm_extraction(
        self,
        raw_text: str,
        job_context: JobContext,
        evidence_bundles: dict[str, SchemaEvidenceBundle],
    ) -> dict[str, list[ExtractedFact]]:
        """Run LLM extraction for fields not well-covered by deterministic extraction."""

        client = self._get_ollama_client()
        if client is None:
            return {}

        # Identify gaps
        gaps = self._identify_gaps(job_context, evidence_bundles)
        if not gaps:
            return {}

        # Build prompt for LLM
        prompt = self._build_llm_prompt(raw_text, gaps, job_context)

        try:
            # Use Ollama client's internal method
            import urllib.request
            payload = {
                "model": self.ollama_model,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.1},
                "messages": [
                    {"role": "system", "content": self._llm_system_prompt()},
                    {"role": "user", "content": prompt},
                ],
            }
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            request = urllib.request.Request(
                f"{self.ollama_base_url}/api/chat",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=self.ollama_timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")

            payload = json.loads(raw)
            content = payload.get("message", {}).get("content", "")

            return self._parse_llm_response(content, gaps)

        except Exception as e:
            logger.warning(f"LLM extraction failed: {e}")
            return {}

    def _identify_gaps(
        self,
        job_context: JobContext,
        evidence_bundles: dict[str, SchemaEvidenceBundle],
    ) -> list[str]:
        """Identify which fields need LLM extraction."""
        gaps = []

        # Check each major field
        if not job_context.company.description:
            gaps.append("company_description")

        if not job_context.description and not job_context.raw_description:
            gaps.append("description")

        if not job_context.responsibilities:
            gaps.append("responsibilities")

        if not job_context.qualifications:
            gaps.append("qualifications")

        if not job_context.technical.required_skills():
            gaps.append("technical_skills")

        if not job_context.legal.sponsorship_details:
            gaps.append("sponsorship_details")

        if not job_context.compensation.benefits:
            gaps.append("benefits")

        if job_context.location.work_mode == WorkMode.UNKNOWN:
            gaps.append("work_mode_details")

        # Only return gaps that have some text to work with
        return gaps[:5]  # Limit to top 5 gaps to keep prompt focused

    def _build_llm_prompt(
        self,
        raw_text: str,
        gaps: list[str],
        job_context: JobContext,
    ) -> str:
        """Build LLM prompt for gap filling."""

        # Truncate text to fit context window
        text = raw_text[:8000]

        gap_descriptions = {
            "company_description": "Company description, mission, values, industry",
            "description": "Full job description narrative",
            "responsibilities": "Key responsibilities and day-to-day tasks",
            "qualifications": "Required and preferred qualifications",
            "technical_skills": "Specific technologies, frameworks, tools required",
            "sponsorship_details": "Visa sponsorship details, eligibility, process",
            "benefits": "Benefits, perks, compensation details beyond salary",
            "work_mode_details": "Remote/hybrid/onsite specifics, timezone requirements",
        }

        gap_list = "\n".join(f"- {g}: {gap_descriptions.get(g, g)}" for g in gaps)

        return f"""Extract the following missing information from this job posting. Return JSON only.

JOB POSTING:
{text}

MISSING FIELDS TO EXTRACT:
{gap_list}

REQUIREMENTS:
- Only extract information EXPLICITLY stated in the job posting
- If information is not mentioned, use null
- Do not infer or assume
- Return valid JSON with these exact keys: {", ".join(gaps)}
- Each value should be a string or null

JSON:"""

    def _llm_system_prompt(self) -> str:
        return """You are a precise job posting analyzer. Extract only explicitly stated information from job postings. Never infer, assume, or hallucinate. Return valid JSON only."""

    def _parse_llm_response(self, content: str, gaps: list[str]) -> dict[str, list[ExtractedFact]]:
        """Parse LLM response into ExtractedFact objects."""
        facts = {}

        try:
            # Try to extract JSON from response
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = content[start:end]
                data = json.loads(json_str)

                for gap in gaps:
                    if gap in data and data[gap]:
                        value = data[gap]
                        if isinstance(value, str) and value.strip():
                            facts[gap] = [ExtractedFact(
                                field_name=gap,
                                value=value,
                                source_text=value[:500],
                                extraction_method=ExtractionMethod.LLM,
                                confidence=0.7,
                                quality=EvidenceQuality.INFERRED,
                                is_explicit=False,
                                inferred_from="llm_extraction",
                            )]
        except Exception as e:
            logger.warning(f"Failed to parse LLM response: {e}")

        return facts

    def _merge_llm_facts(
        self,
        evidence_bundles: dict[str, EvidenceEvidenceBundle],
        llm_facts: dict[str, list[ExtractedFact]],
    ) -> None:
        """Merge LLM facts into evidence bundles."""
        for category, facts in llm_facts.items():
            if category not in evidence_bundles:
                evidence_bundles[category] = EvidenceEvidenceBundle()
            bundle = evidence_bundles[category]
            for fact in facts:
                bundle.add_fact(fact)

    def _validate_completeness(
        self,
        job_context: JobContext,
        evidence_bundles: dict[str, SchemaEvidenceBundle],
    ) -> list[str]:
        """Validate completeness and generate warnings."""
        warnings = []

        if not job_context.title:
            warnings.append("Missing job title")

        if not job_context.company.name:
            warnings.append("Missing company name")

        if not job_context.description and not job_context.raw_description:
            warnings.append("Missing job description")

        if job_context.location.work_mode == WorkMode.UNKNOWN:
            warnings.append("Work mode not identified")

        if job_context.employment_type == EmploymentType.UNKNOWN:
            warnings.append("Employment type not identified")

        if job_context.seniority == SeniorityLevel.UNKNOWN:
            warnings.append("Seniority level not identified")

        if job_context.job_family == JobFamily.OTHER:
            warnings.append("Job family not identified")

        if not job_context.technical.required_skills():
            warnings.append("No technical skills extracted")

        if job_context.legal.sponsorship_status == SponsorshipStatus.UNKNOWN:
            warnings.append("Sponsorship status not mentioned")

        if job_context.completeness == "minimal":
            warnings.append("Overall extraction completeness is minimal")

        return warnings


# Convenience function for simple usage
def extract_job_context(
    raw_text: str,
    source_url: str = "",
    job_id: str = "",
    title: str = "",
    company_name: str = "",
    enable_llm: bool = False,
) -> ExtractionResult:
    """Convenience function to extract job context."""
    extractor = JDExporter(enable_llm=enable_llm)
    return extractor.extract(raw_text, source_url, job_id, title, company_name)
