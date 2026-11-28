"""JD Intelligence Engine — Detailed Job Description Analysis for Resume Generation.

This module extends the existing JD extraction with deep analysis capabilities:
- Requirement classification (mandatory/preferred/bonus/responsibility/behavioral/domain)
- Priority assignment based on explicit wording, repetition, position
- Keyword extraction for ATS optimization
- Structured output validated with Pydantic
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from apps.application_intelligence.context.jd_extractor import JDExporter
from apps.application_intelligence.context.schemas import (
    JobAnalysis,
    JobContext,
    JobRequirement,
    RequirementClassification,
    RequirementPriority,
)

logger = logging.getLogger(__name__)


class JDIntelligenceEngine:
    """Deep job description analysis for resume tailoring."""

    def __init__(
        self,
        ollama_model: str = "qwen3.5:9b",
        ollama_base_url: str = "http://127.0.0.1:11434",
        ollama_timeout: float = 120.0,
        enable_llm: bool = True,
    ):
        self.extractor = JDExporter(
            ollama_model=ollama_model,
            ollama_base_url=ollama_base_url,
            ollama_timeout=ollama_timeout,
            enable_llm=enable_llm,
        )
        self.enable_llm = enable_llm

    def analyze(self, raw_text: str, job_id: str = "", title: str = "", company_name: str = "", source_url: str = "") -> JobAnalysis:
        """Perform complete JD analysis for resume generation."""

        # Step 1: Extract structured JobContext (existing pipeline)
        extraction_result = self.extractor.extract(
            raw_text=raw_text,
            source_url=source_url,
            job_id=job_id,
            title=title,
            company_name=company_name,
        )
        job_context = extraction_result.job_context

        # Step 2: Detailed requirement analysis
        requirements = self._analyze_requirements(job_context, raw_text)

        # Step 3: Keyword extraction for ATS
        jd_keywords = self._extract_keywords(job_context, raw_text)

        # Step 4: Technology categorization
        primary_tech, secondary_tech = self._categorize_technologies(job_context)

        # Step 5: Requirement categorization
        behavioral_reqs = self._extract_behavioral_requirements(raw_text)
        domain_reqs = self._extract_domain_requirements(raw_text)

        # Step 6: Build JobAnalysis
        analysis = JobAnalysis(
            job_id=job_context.job_id or job_id,
            company=job_context.company.name,
            title=job_context.title,
            role_family=job_context.job_family.value if job_context.job_family else "other",
            seniority=job_context.seniority.value if job_context.seniority else None,
            responsibilities=self._parse_responsibilities(job_context, raw_text),
            requirements=requirements,
            primary_technologies=primary_tech,
            secondary_technologies=secondary_tech,
            preferred_skills=[s.name for s in job_context.technical.preferred_skills()],
            behavioral_requirements=behavioral_reqs,
            domain_requirements=domain_reqs,
            jd_keywords=jd_keywords,
            job_context=job_context,
        )

        return analysis

    def _analyze_requirements(self, job_context: JobContext, raw_text: str) -> list[JobRequirement]:
        """Classify and prioritize all requirements from JD."""
        requirements = []
        req_id_counter = 0

        # Process technical skills
        for skill in job_context.technical.required_skills():
            req_id_counter += 1
            priority = self._assess_skill_priority(skill.name, raw_text, True)
            classification = RequirementClassification.MANDATORY

            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=f"Required: {skill.name}" + (f" ({skill.years_experience}+ years)" if skill.years_experience else ""),
                category="technical",
                classification=classification,
                priority=priority,
                mandatory=True,
                keywords=[skill.name.lower()],
                evidence_text=skill.evidence.facts[0].source_text if skill.evidence.facts else "",
                source_section=skill.evidence.facts[0].source_section if skill.evidence.facts and skill.evidence.facts[0].source_section else "",
            ))

        for skill in job_context.technical.preferred_skills():
            req_id_counter += 1
            priority = self._assess_skill_priority(skill.name, raw_text, False)
            classification = RequirementClassification.PREFERRED

            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=f"Preferred: {skill.name}" + (f" ({skill.years_experience}+ years)" if skill.years_experience else ""),
                category="technical",
                classification=classification,
                priority=priority,
                mandatory=False,
                keywords=[skill.name.lower()],
                evidence_text=skill.evidence.facts[0].source_text if skill.evidence.facts else "",
                source_section=skill.evidence.facts[0].source_section if skill.evidence.facts and skill.evidence.facts[0].source_section else "",
            ))

        # Process experience requirements
        if job_context.experience.minimum_years is not None:
            req_id_counter += 1
            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=f"Minimum {job_context.experience.minimum_years} years of professional experience",
                category="experience",
                classification=RequirementClassification.MANDATORY,
                priority=RequirementPriority.CRITICAL,
                mandatory=True,
                keywords=["experience", f"{job_context.experience.minimum_years} years"],
                evidence_text=job_context.experience.evidence.facts[0].source_text if job_context.experience.evidence.facts else "",
                source_section="experience",
            ))

        if job_context.experience.domain_experience:
            req_id_counter += 1
            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=f"Domain experience: {job_context.experience.domain_experience}",
                category="domain",
                classification=RequirementClassification.MANDATORY,
                priority=RequirementPriority.HIGH,
                mandatory=True,
                keywords=[job_context.experience.domain_experience.lower()],
                evidence_text=job_context.experience.evidence.facts[0].source_text if job_context.experience.evidence.facts else "",
                source_section="experience",
            ))

        # Process responsibilities from text
        resp_requirements = self._extract_responsibility_requirements(raw_text)
        for resp in resp_requirements:
            req_id_counter += 1
            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=resp["description"],
                category="responsibility",
                classification=RequirementClassification.RESPONSIBILITY,
                priority=resp["priority"],
                mandatory=True,
                keywords=resp["keywords"],
                evidence_text=resp["evidence_text"],
                source_section="responsibilities",
            ))

        # Process education requirements
        if job_context.education.minimum_qualification:
            req_id_counter += 1
            requirements.append(JobRequirement(
                requirement_id=f"req_{req_id_counter:03d}",
                description=f"Education: {job_context.education.minimum_qualification}" +
                           (f" in {job_context.education.relevant_degrees[0].field_of_study}" if job_context.education.relevant_degrees else ""),
                category="education",
                classification=RequirementClassification.MANDATORY,
                priority=RequirementPriority.HIGH,
                mandatory=True,
                keywords=[job_context.education.minimum_qualification.lower()],
                evidence_text=job_context.education.evidence.facts[0].source_text if job_context.education.evidence.facts else "",
                source_section="education",
            ))

        return requirements

    def _assess_skill_priority(self, skill_name: str, raw_text: str, is_required: bool) -> RequirementPriority:
        """Assess priority of a skill based on JD text analysis."""
        skill_lower = skill_name.lower()
        text_lower = raw_text.lower()

        # Count occurrences
        count = text_lower.count(skill_lower)

        # Check for emphasis words near the skill
        emphasis_patterns = [
            rf"strong.{skill_lower}",
            rf"expert.{skill_lower}",
            rf"deep.{skill_lower}",
            rf"advanced.{skill_lower}",
            rf"proficiency.{skill_lower}",
            rf"mastery.{skill_lower}",
            rf"must.have.{skill_lower}",
            rf"required.{skill_lower}",
            rf"essential.{skill_lower}",
            rf"critical.{skill_lower}",
        ]

        emphasis_count = sum(1 for pattern in emphasis_patterns if re.search(pattern, text_lower))

        # Position check - early in document is higher priority
        first_occurrence = text_lower.find(skill_lower)
        position_score = 1.0
        if first_occurrence != -1:
            relative_pos = first_occurrence / max(1, len(text_lower))
            if relative_pos < 0.2:
                position_score = 1.5
            elif relative_pos < 0.5:
                position_score = 1.0
            else:
                position_score = 0.7

        # Base priority from required status
        base_score = 3 if is_required else 2

        # Calculate composite score
        score = base_score + (count * 0.3) + (emphasis_count * 0.5) + (position_score - 1.0)

        if score >= 4.5:
            return RequirementPriority.CRITICAL
        elif score >= 3.5:
            return RequirementPriority.HIGH
        elif score >= 2.5:
            return RequirementPriority.MEDIUM
        elif score >= 1.5:
            return RequirementPriority.LOW
        else:
            return RequirementPriority.NICE_TO_HAVE

    def _extract_keywords(self, job_context: JobContext, raw_text: str) -> list[str]:
        """Extract important keywords for ATS optimization."""
        keywords = set()

        # Add all required skills
        for skill in job_context.technical.required_skills():
            keywords.add(skill.name.lower())

        # Add preferred skills
        for skill in job_context.technical.preferred_skills():
            keywords.add(skill.name.lower())

        # Add technologies from experience
        for tech in job_context.experience.relevant_technologies:
            keywords.add(tech.lower())

        # Extract compound keywords from text (multi-word phrases)
        text_lower = raw_text.lower()

        # Common compound patterns
        compound_patterns = [
            r"\b(?:rest|graphql)\s+api\b",
            r"\bmicroservices\s+architecture\b",
            r"\bdistributed\s+systems?\b",
            r"\bhigh\s+(?:availability|performance|scalability)\b",
            r"\bci/cd\s+pipeline\b",
            r"\btest\s+automation\b",
            r"\bcode\s+review\b",
            r"\bdesign\s+patterns?\b",
            r"\bdata\s+structures?\b",
            r"\balgorithms?\b",
            r"\bobject.oriented\b",
            r"\bdesign\s+systems?\b",
            r"\buser\s+experience\b",
            r"\bproduct\s+management\b",
            r"\bagile\s+methodology\b",
            r"\bscrum|kanban\b",
            r"\bversion\s+control\b",
            r"\bgit\s+workflow\b",
        ]

        for pattern in compound_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                keywords.add(match.replace(" ", "_"))

        # Extract capitalized technical terms (likely proper nouns for technologies)
        tech_terms = re.findall(r'\b[A-Z][a-z]+(?:\.[a-z]+)?(?:\s+[A-Z][a-z]+)*\b', raw_text)
        known_techs = {
            'Python', 'JavaScript', 'TypeScript', 'React', 'Node.js', 'Next.js', 'Django', 'FastAPI',
            'PostgreSQL', 'MongoDB', 'Redis', 'Docker', 'Kubernetes', 'AWS', 'GCP', 'Azure',
            'GraphQL', 'REST', 'API', 'CI/CD', 'Git', 'Linux', 'SQL', 'NoSQL', 'Microservices',
            'LangChain', 'Ollama', 'RAG', 'LLM', 'Vector', 'Embedding', 'Neo4j', 'Elasticsearch',
            'Kafka', 'RabbitMQ', 'gRPC', 'Terraform', 'Ansible', 'Prometheus', 'Grafana',
            'Tailwind', 'Framer', 'GSAP', 'Webpack', 'Vite', 'Jest', 'PyTest', 'Cypress'
        }
        for term in tech_terms:
            if term in known_techs:
                keywords.add(term.lower())

        return sorted(keywords)

    def _categorize_technologies(self, job_context: JobContext) -> tuple[list[str], list[str]]:
        """Separate technologies into primary (required) and secondary (preferred/nice-to-have)."""
        primary = set()
        secondary = set()

        # All required skills are primary
        for skill in job_context.technical.required_skills():
            primary.add(skill.name)

        # Preferred skills are secondary
        for skill in job_context.technical.preferred_skills():
            if skill.name not in primary:
                secondary.add(skill.name)

        # Experience relevant technologies
        for tech in job_context.experience.relevant_technologies:
            if tech not in primary:
                secondary.add(tech)

        return sorted(primary), sorted(secondary)

    def _extract_behavioral_requirements(self, raw_text: str) -> list[str]:
        """Extract behavioral/soft skill requirements from JD."""
        behavioral = []
        text_lower = raw_text.lower()

        behavioral_patterns = {
            "communication": ["communication", "communicate", "articulate", "present", "stakeholder"],
            "collaboration": ["collaborat", "teamwork", "cross.functional", "partner", "work with"],
            "leadership": ["lead", "mentor", "guide", "ownership", "initiative", "drive"],
            "problem_solving": ["problem.solv", "analytical", "debug", "troubleshoot", "root.cause"],
            "adaptability": ["adapt", "learn", "fast.paced", "dynamic", "ambiguity"],
            "time_management": ["prioritiz", "deadline", "time.manag", "organize", "plan"],
            "customer_focus": ["customer", "user.focus", "user.experience", "empathy", "product.mindset"],
        }

        for category, patterns in behavioral_patterns.items():
            count = sum(text_lower.count(p) for p in patterns)
            if count > 0:
                behavioral.append(category.replace("_", " "))

        return behavioral

    def _extract_domain_requirements(self, raw_text: str) -> list[str]:
        """Extract domain-specific requirements from JD."""
        domain = []
        text_lower = raw_text.lower()

        domains = {
            "fintech": ["fintech", "financial", "banking", "payments", "trading", "crypto", "blockchain", "regulatory", "compliance"],
            "healthtech": ["health", "medical", "clinical", "patient", "hipaa", "pharma", "biotech", "fda", "ehr"],
            "edtech": ["education", "learning", "course", "student", "university", "school", "lms", "assessment"],
            "ecommerce": ["ecommerce", "e-commerce", "retail", "marketplace", "shopping", "merchant", "cart", "checkout"],
            "saas": ["saas", "b2b", "software", "platform", "api", "subscription", "multi.tenant", "scalability"],
            "ai_ml": ["ai", "machine learning", "ml", "llm", "nlp", "computer vision", "deep learning", "training", "inference", "model"],
            "cybersecurity": ["security", "cyber", "encryption", "authentication", "authorization", "vulnerability", "penetration", "soc", "compliance"],
            "devtools": ["developer", "devtools", "ide", "cli", "api", "sdk", "framework", "library", "tooling", "dx", "developer experience"],
            "gaming": ["gaming", "game", "unreal", "unity", "multiplayer", "esports", "graphics", "rendering", "physics"],
            "logistics": ["logistics", "supply chain", "shipping", "warehouse", "fleet", "delivery", "inventory", "route optimization"],
            "data_engineering": ["data engineering", "etl", "data pipeline", "spark", "kafka", "airflow", "data warehouse", "lakehouse", "analytics"],
        }

        for domain_name, keywords in domains.items():
            if any(kw in text_lower for kw in keywords):
                domain.append(domain_name)

        return domain

    def _extract_responsibility_requirements(self, raw_text: str) -> list[dict]:
        """Extract responsibility requirements with priority from JD text."""
        responsibilities = []

        # Look for responsibility sections
        resp_section = self._find_section(raw_text, ["responsibilities", "duties", "role", "what you'll do", "key responsibilities"])
        if not resp_section:
            # Try qualifications/requirements section
            resp_section = self._find_section(raw_text, ["requirements", "qualifications", "what we're looking for"])

        if resp_section:
            # Split into bullet points
            bullets = re.split(r'\n\s*[•\-\*]\s*', resp_section)
            for bullet in bullets:
                bullet = bullet.strip()
                if len(bullet) > 20:  # Filter out noise
                    priority = self._assess_responsibility_priority(bullet)
                    keywords = self._extract_bullet_keywords(bullet)
                    responsibilities.append({
                        "description": bullet,
                        "priority": priority,
                        "keywords": keywords,
                        "evidence_text": bullet,
                    })

        return responsibilities

    def _find_section(self, text: str, headers: list[str]) -> Optional[str]:
        """Find a section by header names."""
        text_lower = text.lower()
        for header in headers:
            idx = text_lower.find(header)
            if idx != -1:
                # Find next section header or end
                next_section = len(text)
                section_headers = ["requirements", "qualifications", "responsibilities", "duties", "benefits", "about", "company", "experience", "education"]
                for h in section_headers:
                    if h == header.lower():
                        continue
                    next_idx = text_lower.find(h, idx + len(header))
                    if next_idx != -1:
                        next_section = min(next_section, next_idx)
                return text[idx:next_section].strip()
        return None

    def _assess_responsibility_priority(self, bullet: str) -> RequirementPriority:
        """Assess priority of a responsibility bullet."""
        bullet_lower = bullet.lower()
        high_indicators = ["lead", "architect", "design", "own", "drive", "strategic", "critical", "core", "primary"]
        medium_indicators = ["develop", "build", "implement", "create", "maintain", "improve", "optimize"]
        low_indicators = ["support", "assist", "participate", "collaborate", "contribute", "help"]

        if any(ind in bullet_lower for ind in high_indicators):
            return RequirementPriority.HIGH
        elif any(ind in bullet_lower for ind in medium_indicators):
            return RequirementPriority.MEDIUM
        elif any(ind in bullet_lower for ind in low_indicators):
            return RequirementPriority.LOW
        return RequirementPriority.MEDIUM

    def _extract_bullet_keywords(self, bullet: str) -> list[str]:
        """Extract keywords from a responsibility bullet."""
        keywords = []
        bullet_lower = bullet.lower()

        # Technical terms
        tech_terms = [
            'python', 'javascript', 'typescript', 'react', 'node.js', 'django', 'fastapi',
            'postgresql', 'mongodb', 'redis', 'docker', 'kubernetes', 'aws', 'gcp', 'azure',
            'graphql', 'rest', 'api', 'microservices', 'ci/cd', 'git', 'linux', 'sql',
            'langchain', 'ollama', 'rag', 'llm', 'vector', 'embedding', 'neo4j',
            'next.js', 'tailwind', 'framer', 'gsap', 'webpack', 'jest', 'pytest'
        ]

        for term in tech_terms:
            if term in bullet_lower:
                keywords.append(term)

        return keywords

    def _parse_responsibilities(self, job_context: JobContext, raw_text: str) -> list[str]:
        """Parse and clean responsibilities from job context and raw text."""
        responsibilities = []

        # Use structured responsibilities if available
        if job_context.responsibilities:
            responsibilities.extend([r.strip() for r in job_context.responsibilities.split('\n') if r.strip()])

        # Fallback to text extraction
        resp_section = self._find_section(raw_text, ["responsibilities", "duties", "what you'll do", "key responsibilities"])
        if resp_section:
            bullets = re.split(r'\n\s*[•\-\*]\s*', resp_section)
            for bullet in bullets:
                bullet = bullet.strip()
                if len(bullet) > 20 and bullet not in responsibilities:
                    responsibilities.append(bullet)

        return responsibilities[:15]  # Limit to top 15


# Convenience function
def analyze_job_description(
    raw_text: str,
    job_id: str = "",
    title: str = "",
    company_name: str = "",
    source_url: str = "",
    enable_llm: bool = False,
) -> JobAnalysis:
    """Convenience function to analyze a job description.

    LLM extraction is opt-in (repository policy): with Ollama reachable but
    slow it blocked for the full 120 s timeout before falling back.
    """
    engine = JDIntelligenceEngine(enable_llm=enable_llm)
    return engine.analyze(raw_text, job_id, title, company_name, source_url)
