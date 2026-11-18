"""Deterministic extractors for Job Description parsing.

Regex-based, zero-LLM utilities that extract structured facts from raw JD text.
Each extractor returns (value, evidence_span, confidence) tuples for provenance tracking.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional
from enum import Enum


class ExtractionMethod(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


class EvidenceQuality(str, Enum):
    EXPLICIT = "explicit"
    INFERRED = "inferred"
    WEAK = "weak"


@dataclass
class ExtractedFact:
    """A single extracted fact with provenance."""
    field_name: str
    value: Any
    source_text: str
    source_section: Optional[str] = None
    source_url: Optional[str] = None
    extraction_method: ExtractionMethod = ExtractionMethod.DETERMINISTIC
    confidence: float = 0.5
    quality: EvidenceQuality = EvidenceQuality.WEAK
    supporting_span: Optional[str] = None
    is_explicit: bool = False
    inferred_from: Optional[str] = None


# ============================================================
# Regex Patterns (compiled once at module load)
# ============================================================

# Salary/Compensation patterns
SALARY_PATTERNS = [
    # $150,000 - $200,000 per year
    re.compile(r"\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*[-–—]\s*\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:per\s+year|/year|annually|per\s+annum)", re.IGNORECASE),
    # $150k - $200k
    re.compile(r"\$\s*(\d{1,3}(?:\.\d+)?)\s*k\s*[-–—]\s*\$\s*(\d{1,3}(?:\.\d+)?)\s*k", re.IGNORECASE),
    # $150,000 per year
    re.compile(r"\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:per\s+year|/year|annually|per\s+annum)", re.IGNORECASE),
    # £/€/₹ patterns
    re.compile(r"[£€₹]\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*[-–—]\s*[£€₹]\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)", re.IGNORECASE),
    # "salary: $150,000"
    re.compile(r"(?:salary|compensation|pay|ctc|package)\s*[:\-]\s*\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)", re.IGNORECASE),
]

# Experience years patterns
EXPERIENCE_YEARS_PATTERNS = [
    # "5+ years", "5 years", "minimum 5 years"
    re.compile(r"(?:minimum|min|at\s+least|require[sd]?|need[sd]?)\s+(\d+)\+?\s*years?", re.IGNORECASE),
    # "3-5 years", "3 to 5 years"
    re.compile(r"(\d+)\s*[-–—]\s*(\d+)\s*years?", re.IGNORECASE),
    # "3+ years of experience"
    re.compile(r"(\d+)\+?\s*years?\s+(?:of\s+)?experience", re.IGNORECASE),
    # "experience: 5 years"
    re.compile(r"experience\s*[:\-]\s*(\d+)\+?\s*years?", re.IGNORECASE),
    # "5 years experience in"
    re.compile(r"(\d+)\+?\s*years?\s+experience\s+in", re.IGNORECASE),
]

# Work mode patterns
WORK_MODE_PATTERNS = {
    "remote": re.compile(r"\b(?:fully\s+)?remote\b|work\s+from\s+(?:home|anywhere|remotely)|distributed\s+team|remote-first", re.IGNORECASE),
    "hybrid": re.compile(r"\bhybrid\b|partially\s+remote|flexible\s+work|office\s+and\s+remote", re.IGNORECASE),
    "onsite": re.compile(r"\bonsite\b|on\s*-\s*site\b|in\s*-\s*office\b|office\s+based|work\s+from\s+office", re.IGNORECASE),
}

# Employment type patterns
EMPLOYMENT_TYPE_PATTERNS = {
    "full_time": re.compile(r"\bfull\s*-\s*time\b|fulltime\b|permanent\b", re.IGNORECASE),
    "part_time": re.compile(r"\bpart\s*-\s*time\b|parttime\b", re.IGNORECASE),
    "contract": re.compile(r"\bcontract\b|contractor\b|freelance\b|temp\b|temporary\b", re.IGNORECASE),
    "internship": re.compile(r"\bintern\b|internship\b|co-op\b|coop\b", re.IGNORECASE),
}

# Sponsorship patterns
SPONSORSHIP_PATTERNS = {
    "explicitly_available": re.compile(r"(?:will|do)\s+sponsor|visa\s+sponsorship\s+(?:available|provided|offered)|sponsor\s+(?:work\s+)?visa|we\s+sponsor|eligible\s+for\s+sponsorship", re.IGNORECASE),
    "explicitly_unavailable": re.compile(r"(?:will\s+not|do\s+not|cannot|unable\s+to)\s+sponsor|no\s+visa\s+sponsorship|sponsorship\s+not\s+(?:available|provided|offered)|we\s+do\s+not\s+sponsor", re.IGNORECASE),
    "case_by_case": re.compile(r"case\s+by\s+case|case-by-case|consider\s+sponsorship|sponsorship\s+considered", re.IGNORECASE),
}

# Work authorization patterns
WORK_AUTH_PATTERNS = {
    "citizenship_required": re.compile(r"(?:must\s+be|require[sd]?)\s+(?:a\s+)?(?:us|u\.s\.|united\s+states)\s+citizen", re.IGNORECASE),
    "permanent_residency_required": re.compile(r"(?:must\s+be|require[sd]?)\s+(?:a\s+)?(?:green\s+card\s+holder|permanent\s+resident|lawful\s+permanent\s+resident)", re.IGNORECASE),
    "work_permit_required": re.compile(r"(?:must\s+have|require[sd]?)\s+(?:valid\s+)?work\s+(?:permit|authorization|authorisation)", re.IGNORECASE),
    "visa_transfer_accepted": re.compile(r"(?:h-?1b|h1b)\s+transfer|visa\s+transfer\s+(?:accepted|welcome|available)", re.IGNORECASE),
}

# Location patterns
LOCATION_PATTERNS = {
    # City, State patterns
    "city_state": re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),\s*([A-Z]{2})\b"),
    # "Location: San Francisco, CA"
    "labeled": re.compile(r"location\s*[:\-]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),\s*([A-Z]{2})", re.IGNORECASE),
    # "Based in New York, NY"
    "based_in": re.compile(r"based\s+in\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),\s*([A-Z]{2})", re.IGNORECASE),
}

# Seniority patterns
SENIORITY_PATTERNS = {
    "internship": [re.compile(r"\bintern\b", re.IGNORECASE)],
    "entry": [re.compile(r"\bentry\s*level\b|\bjr\b|\bjunior\b|0\s*[-–—]\s*2\s*years?|new\s+grad", re.IGNORECASE)],
    "junior": [re.compile(r"\bjunior\b|1\s*[-–—]\s*3\s*years?|early\s+career", re.IGNORECASE)],
    "mid": [re.compile(r"\bmid\s*level\b|2\s*[-–—]\s*5\s*years?|3\s*[-–—]\s*5\s*years?", re.IGNORECASE)],
    "senior": [re.compile(r"\bsenior\b|sr\.?\s*[A-Z]|5\s*[-–—]\s*8\s*years?|lead\s+(?!to)", re.IGNORECASE)],
    "staff": [re.compile(r"\bstaff\b|principal\s+(?!engineer)|8\s*[-–—]\s*12\s*years?", re.IGNORECASE)],
    "principal": [re.compile(r"\bprincipal\b|12\+?\s*years?", re.IGNORECASE)],
    "lead": [re.compile(r"\blead\b(?!ing)|\bteam\s+lead\b", re.IGNORECASE)],
    "manager": [re.compile(r"\bmanager\b|\bengineering\s+manager\b|\bengineering\s+lead\b", re.IGNORECASE)],
    "director": [re.compile(r"\bdirector\b|\bvp\b|\bvice\s+president\b", re.IGNORECASE)],
}

# Job family patterns
JOB_FAMILY_PATTERNS = {
    "backend_engineering": [
        re.compile(r"\bbackend\b|\bback\s*end\b|\bserver\s*side\b|\bapi\b|\bmicroservice", re.IGNORECASE),
        re.compile(r"\bjava\b|\bspring\b|\bnode\.?js\b|\bexpress\b|\bpython\b|\bdjango\b|\bflask\b|\bfastapi\b|\bgo\b|\bgolang\b|\brust\b|\bc\+\+\b|\bc#\b|\b\.net\b", re.IGNORECASE),
    ],
    "frontend_engineering": [
        re.compile(r"\bfrontend\b|\bfront\s*end\b|\bclient\s*side\b|\bui\b|\bux\b", re.IGNORECASE),
        re.compile(r"\breact\b|\bvue\b|\bangular\b|\bsvelte\b|\btypescript\b|\bjavascript\b|\bhtml\b|\bcss\b", re.IGNORECASE),
    ],
    "full_stack_engineering": [
        re.compile(r"\bfull\s*stack\b|\bfullstack\b|\bend\s*to\s*end\b", re.IGNORECASE),
    ],
    "ai_engineering": [
        re.compile(r"\bai\s*engineer\b|\bartificial\s+intelligence\s+engineer\b|\bllm\b|\bgenai\b|\bgenerative\s+ai\b", re.IGNORECASE),
    ],
    "ml_engineering": [
        re.compile(r"\bml\s*engineer\b|\bmachine\s+learning\s+engineer\b|\bmlops\b|\bpytorch\b|\btensorflow\b|\bscikit", re.IGNORECASE),
    ],
    "data_engineering": [
        re.compile(r"\bdata\s*engineer\b|\betl\b|\bdata\s+pipeline\b|\bspark\b|\bkafka\b|\bairflow\b|\bsnowflake\b|\bdbt\b", re.IGNORECASE),
    ],
    "devops_sre": [
        re.compile(r"\bdevops\b|\bsre\b|\bsite\s+reliability\b|\bkubernetes\b|\bk8s\b|\bdocker\b|\bterraform\b|\bansible\b|\bci/cd\b", re.IGNORECASE),
    ],
    "cloud_engineering": [
        re.compile(r"\bcloud\s*engineer\b|\baws\b|\bazure\b|\bgcp\b|\bgoogle\s+cloud\b", re.IGNORECASE),
    ],
    "security_engineering": [
        re.compile(r"\bsecurity\s*engineer\b|\bappsec\b|\bdevsecops\b|\bpenetration\s+test\b|\bcryptography\b", re.IGNORECASE),
    ],
    "mobile_development": [
        re.compile(r"\bmobile\b|\bios\b|\bandroid\b|\bswift\b|\bkotlin\b|\bflutter\b|\breact\s+native\b", re.IGNORECASE),
    ],
    "qa_testing": [
        re.compile(r"\bqa\b|\bquality\s+assurance\b|\btest\s*engineer\b|\bsdet\b|\bautomation\s+test", re.IGNORECASE),
    ],
    "data_science": [
        re.compile(r"\bdata\s*scientist\b|\bdata\s+science\b|\bml\s*research\b|\bdeep\s+learning\b|\bnlp\b|\bcomputer\s+vision\b", re.IGNORECASE),
    ],
    "engineering_management": [
        re.compile(r"\bengineering\s+manager\b|\btech\s+lead\b|\bengineering\s+lead\b|\bdirector\s+of\s+engineering\b", re.IGNORECASE),
    ],
}

# Skills/Technology patterns (common technologies)
TECH_SKILLS = {
    "programming_languages": [
        "python", "java", "javascript", "typescript", "go", "golang", "rust", "c++", "c#", "c sharp", ".net", "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "sql", "bash", "powershell",
    ],
    "frameworks": [
        "react", "vue", "angular", "svelte", "next.js", "nextjs", "nuxt", "django", "flask", "fastapi", "spring", "spring boot", "express", "nestjs", "gin", "echo", "fiber", "rails", "laravel", "phoenix",
    ],
    "databases": [
        "postgresql", "postgres", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "dynamodb", "snowflake", "bigquery", "redshift", "clickhouse", "sqlite", "mariadb", "oracle", "sql server",
    ],
    "cloud_platforms": [
        "aws", "azure", "gcp", "google cloud", "google cloud platform", "cloudflare", "vercel", "netlify", "heroku", "digitalocean", "linode",
    ],
    "infrastructure": [
        "kubernetes", "k8s", "docker", "terraform", "ansible", "helm", "istio", "linkerd", "consul", "vault", "nomad", "packer", "vagrant",
    ],
    "devops": [
        "ci/cd", "cicd", "jenkins", "gitlab ci", "github actions", "circleci", "travis", "argocd", "flux", "spinnaker", "tekton",
    ],
    "architecture": [
        "microservices", "monolith", "event-driven", "serverless", "graphql", "rest", "grpc", "message queue", "kafka", "rabbitmq", "nats", "redis pub/sub",
    ],
    "tools": [
        "git", "github", "gitlab", "bitbucket", "jira", "confluence", "notion", "slack", "figma", "postman", "swagger", "openapi", "datadog", "new relic", "grafana", "prometheus", "elk", "splunk",
    ],
}

# Education patterns
EDUCATION_PATTERNS = {
    "phd": re.compile(r"\bph\.?d\.?\b|\bdoctorate\b|\bdoctoral\b", re.IGNORECASE),
    "masters": re.compile(r"\bmaster'?s?\b|\bms\b|\bm\.?s\.?\b|\bma\b|\bm\.?a\.?\b|\bmsc\b|\bm\.?sc\.?\b|\bms\.?\b|\bme\b|\bmeng\b|\bm\.?eng\.?\b", re.IGNORECASE),
    "bachelors": re.compile(r"\bbachelor'?s?\b|\bbs\b|\bb\.?s\.?\b|\bba\b|\bb\.?a\.?\b|\bbsc\b|\bb\.?sc\.?\b|\bbe\b|\bb\.?e\.?\b|\bbtech\b|\bb\.?tech\.?\b|\bme\b|\bm\.?e\.?\b", re.IGNORECASE),
    "associates": re.compile(r"\bassociate'?s?\b|\baa\b|\ba\.?a\.?\b|\bas\b|\ba\.?s\.?\b", re.IGNORECASE),
}

# Section heading patterns (for splitting JD into sections)
SECTION_HEADINGS = [
    "about the job", "about the role", "what you will do", "what you'll do", "responsibilities",
    "requirements", "qualifications", "who you are", "what we're looking for", "what we are looking for",
    "skills", "technical skills", "requirements", "experience", "education", "benefits", "perks",
    "compensation", "salary", "location", "work arrangement", "work mode", "remote", "hybrid", "onsite",
    "about the company", "about us", "company overview", "our mission", "our values",
]


# ============================================================
# Core Extraction Functions
# ============================================================

def extract_salary(text: str) -> list[ExtractedFact]:
    """Extract salary/compensation information from text."""
    facts = []
    for pattern in SALARY_PATTERNS:
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 100)
            span_end = min(len(text), match.end() + 100)
            supporting_span = text[span_start:span_end]

            groups = match.groups()
            if len(groups) >= 2 and groups[0] and groups[1]:
                # Range: $150,000 - $200,000
                min_val = float(groups[0].replace(",", ""))
                max_val = float(groups[1].replace(",", ""))
                facts.append(ExtractedFact(
                    field_name="salary_range",
                    value={"min": min_val, "max": max_val, "currency": "USD"},
                    source_text=match.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.9,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))
            elif len(groups) >= 1 and groups[0]:
                # Single value: $150,000 per year
                val = float(groups[0].replace(",", ""))
                facts.append(ExtractedFact(
                    field_name="salary_single",
                    value={"value": val, "currency": "USD"},
                    source_text=match.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.8,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))
    return facts


def extract_experience_years(text: str) -> list[ExtractedFact]:
    """Extract years of experience requirements."""
    facts = []
    min_years = None
    max_years = None

    for pattern in EXPERIENCE_YEARS_PATTERNS:
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 100)
            span_end = min(len(text), match.end() + 100)
            supporting_span = text[span_start:span_end]

            groups = match.groups()
            if len(groups) >= 2 and groups[0] and groups[1]:
                # Range: 3-5 years
                low = int(groups[0])
                high = int(groups[1])
                if min_years is None or low < min_years:
                    min_years = low
                if max_years is None or high > max_years:
                    max_years = high
                facts.append(ExtractedFact(
                    field_name="experience_years_range",
                    value={"min": low, "max": high},
                    source_text=match.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.85,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))
            elif len(groups) >= 1 and groups[0]:
                # Single: 5 years, 5+ years
                years = int(groups[0])
                if "+" in match.group(0) or "plus" in match.group(0).lower():
                    if min_years is None or years < min_years:
                        min_years = years
                    facts.append(ExtractedFact(
                        field_name="experience_min_years",
                        value=years,
                        source_text=match.group(0),
                        supporting_span=supporting_span,
                        extraction_method=ExtractionMethod.DETERMINISTIC,
                        confidence=0.85,
                        quality=EvidenceQuality.EXPLICIT,
                        is_explicit=True,
                    ))
                else:
                    if min_years is None or years < min_years:
                        min_years = years
                    if max_years is None or years > max_years:
                        max_years = years
                    facts.append(ExtractedFact(
                        field_name="experience_years",
                        value=years,
                        source_text=match.group(0),
                        supporting_span=supporting_span,
                        extraction_method=ExtractionMethod.DETERMINISTIC,
                        confidence=0.8,
                        quality=EvidenceQuality.EXPLICIT,
                        is_explicit=True,
                    ))

    # Add summary fact if we found any
    if min_years is not None or max_years is not None:
        facts.append(ExtractedFact(
            field_name="experience_summary",
            value={"min_years": min_years, "max_years": max_years},
            source_text="aggregated",
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=0.9,
            quality=EvidenceQuality.EXPLICIT if min_years is not None else EvidenceQuality.INFERRED,
            is_explicit=min_years is not None,
        ))

    return facts


def extract_work_mode(text: str) -> list[ExtractedFact]:
    """Extract work mode (remote/hybrid/onsite)."""
    facts = []
    found_modes = []

    for mode, pattern in WORK_MODE_PATTERNS.items():
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 50)
            span_end = min(len(text), match.end() + 50)
            supporting_span = text[span_start:span_end]

            facts.append(ExtractedFact(
                field_name="work_mode",
                value=mode,
                source_text=match.group(0),
                supporting_span=supporting_span,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.9,
                quality=EvidenceQuality.EXPLICIT,
                is_explicit=True,
            ))
            found_modes.append(mode)

    return facts


def extract_employment_type(text: str) -> list[ExtractedFact]:
    """Extract employment type."""
    facts = []

    for emp_type, pattern in EMPLOYMENT_TYPE_PATTERNS.items():
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 50)
            span_end = min(len(text), match.end() + 50)
            supporting_span = text[span_start:span_end]

            facts.append(ExtractedFact(
                field_name="employment_type",
                value=emp_type,
                source_text=match.group(0),
                supporting_span=supporting_span,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.9,
                quality=EvidenceQuality.EXPLICIT,
                is_explicit=True,
            ))

    return facts


def extract_sponsorship(text: str) -> list[ExtractedFact]:
    """Extract visa sponsorship status."""
    facts = []

    for status, pattern in SPONSORSHIP_PATTERNS.items():
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 100)
            span_end = min(len(text), match.end() + 100)
            supporting_span = text[span_start:span_end]

            facts.append(ExtractedFact(
                field_name="sponsorship_status",
                value=status,
                source_text=match.group(0),
                supporting_span=supporting_span,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.9,
                quality=EvidenceQuality.EXPLICIT,
                is_explicit=True,
            ))

    return facts


def extract_work_authorization(text: str) -> list[ExtractedFact]:
    """Extract work authorization requirements."""
    facts = []

    for req_type, pattern in WORK_AUTH_PATTERNS.items():
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 100)
            span_end = min(len(text), match.end() + 100)
            supporting_span = text[span_start:span_end]

            facts.append(ExtractedFact(
                field_name="work_authorization",
                value=req_type,
                source_text=match.group(0),
                supporting_span=supporting_span,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.9,
                quality=EvidenceQuality.EXPLICIT,
                is_explicit=True,
            ))

    return facts


def extract_location(text: str) -> list[ExtractedFact]:
    """Extract job location information."""
    facts = []

    # Try labeled location first (highest confidence)
    for pattern in [LOCATION_PATTERNS["labeled"], LOCATION_PATTERNS["based_in"]]:
        for match in pattern.finditer(text):
            span_start = max(0, match.start() - 50)
            span_end = min(len(text), match.end() + 50)
            supporting_span = text[span_start:span_end]

            if match.groups():
                city, state = match.groups()[:2]
                facts.append(ExtractedFact(
                    field_name="location",
                    value={"city": city, "state": state, "country": "US"},
                    source_text=match.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.95,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))

    # Generic city, state pattern (lower confidence, more false positives)
    for match in LOCATION_PATTERNS["city_state"].finditer(text):
        # Skip if it's in a sentence that looks like an example or generic
        context = text[max(0, match.start()-100):match.end()+100].lower()
        if any(skip in context for skip in ["example", "e.g.", "i.e.", "such as", "like"]):
            continue

        span_start = max(0, match.start() - 50)
        span_end = min(len(text), match.end() + 50)
        supporting_span = text[span_start:span_end]

        if match.groups():
            city, state = match.groups()[:2]
            facts.append(ExtractedFact(
                field_name="location",
                value={"city": city, "state": state, "country": "US"},
                source_text=match.group(0),
                supporting_span=supporting_span,
                extraction_method=ExtractionMethod.DETERMINISTIC,
                confidence=0.6,
                quality=EvidenceQuality.WEAK,
                is_explicit=False,
            ))

    return facts


def extract_seniority(text: str) -> list[ExtractedFact]:
    """Extract seniority level from job title and description."""
    facts = []
    scores = {}

    # Check job title area first (first 500 chars typically)
    title_area = text[:500].lower()
    full_text = text.lower()

    for level, patterns in SENIORITY_PATTERNS.items():
        for pattern in patterns:
            # Title area matches get higher confidence
            title_matches = list(pattern.finditer(title_area))
            if title_matches:
                scores[level] = scores.get(level, 0) + len(title_matches) * 3
                for match in title_matches:
                    span_start = max(0, match.start() - 50)
                    span_end = min(len(text), match.end() + 50)
                    supporting_span = text[span_start:span_end]
                    facts.append(ExtractedFact(
                        field_name="seniority",
                        value=level,
                        source_text=match.group(0),
                        supporting_span=supporting_span,
                        extraction_method=ExtractionMethod.DETERMINISTIC,
                        confidence=0.85,
                        quality=EvidenceQuality.EXPLICIT,
                        is_explicit=True,
                    ))

            # Full text matches
            full_matches = list(pattern.finditer(full_text))
            if full_matches:
                scores[level] = scores.get(level, 0) + len(full_matches)

    # Add summary with highest scoring level
    if scores:
        best_level = max(scores, key=scores.get)
        facts.append(ExtractedFact(
            field_name="seniority_summary",
            value={"level": best_level, "scores": scores},
            source_text="aggregated",
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=0.7,
            quality=EvidenceQuality.INFERRED,
            is_explicit=False,
        ))

    return facts


def extract_job_family(text: str) -> list[ExtractedFact]:
    """Extract job family/technical specialization."""
    facts = []
    scores = {}
    full_text = text.lower()

    for family, pattern_groups in JOB_FAMILY_PATTERNS.items():
        family_score = 0
        matched_terms = []

        for pattern in pattern_groups:
            matches = list(pattern.finditer(full_text))
            if matches:
                family_score += len(matches) * 2
                for match in matches:
                    matched_terms.append(match.group(0))

        if family_score > 0:
            scores[family] = family_score
            # Add individual matches as evidence
            for pattern in pattern_groups:
                for match in pattern.finditer(full_text):
                    span_start = max(0, match.start() - 50)
                    span_end = min(len(text), match.end() + 50)
                    supporting_span = text[span_start:span_end]
                    facts.append(ExtractedFact(
                        field_name="job_family_signal",
                        value={"family": family, "term": match.group(0)},
                        source_text=match.group(0),
                        supporting_span=supporting_span,
                        extraction_method=ExtractionMethod.DETERMINISTIC,
                        confidence=0.6,
                        quality=EvidenceQuality.WEAK,
                        is_explicit=False,
                    ))

    # Add summary
    if scores:
        best_family = max(scores, key=scores.get)
        facts.append(ExtractedFact(
            field_name="job_family_summary",
            value={"family": best_family, "scores": scores},
            source_text="aggregated",
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=0.7,
            quality=EvidenceQuality.INFERRED,
            is_explicit=False,
        ))

    return facts


def extract_skills(text: str) -> list[ExtractedFact]:
    """Extract technical skills mentioned in the JD."""
    facts = []
    full_text = text.lower()
    found_skills = {}

    for category, skills in TECH_SKILLS.items():
        for skill in skills:
            # Word boundary matching to avoid partial matches
            pattern = re.compile(rf"\b{re.escape(skill)}\b", re.IGNORECASE)
            matches = list(pattern.finditer(full_text))
            if matches:
                found_skills[skill] = {
                    "category": category,
                    "count": len(matches),
                    "spans": [text[max(0, m.start()-50):min(len(text), m.end()+50)] for m in matches[:3]]
                }
                # Add first match as explicit evidence
                m = matches[0]
                span_start = max(0, m.start() - 50)
                span_end = min(len(text), m.end() + 50)
                supporting_span = text[span_start:span_end]
                facts.append(ExtractedFact(
                    field_name="skill",
                    value={"name": skill, "category": category},
                    source_text=m.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.8,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))

    # Add summary
    if found_skills:
        facts.append(ExtractedFact(
            field_name="skills_summary",
            value=found_skills,
            source_text="aggregated",
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=0.75,
            quality=EvidenceQuality.INFERRED,
            is_explicit=False,
        ))

    return facts


def extract_education(text: str) -> list[ExtractedFact]:
    """Extract education requirements."""
    facts = []
    full_text = text.lower()
    found_levels = []

    for level, pattern in EDUCATION_PATTERNS.items():
        matches = list(pattern.finditer(full_text))
        if matches:
            found_levels.append(level)
            for match in matches:
                span_start = max(0, match.start() - 50)
                span_end = min(len(text), match.end() + 50)
                supporting_span = text[span_start:span_end]
                facts.append(ExtractedFact(
                    field_name="education_requirement",
                    value=level,
                    source_text=match.group(0),
                    supporting_span=supporting_span,
                    extraction_method=ExtractionMethod.DETERMINISTIC,
                    confidence=0.8,
                    quality=EvidenceQuality.EXPLICIT,
                    is_explicit=True,
                ))

    if found_levels:
        # Determine minimum qualification (highest level found)
        level_order = ["phd", "masters", "bachelors", "associates"]
        min_qual = min(found_levels, key=lambda x: level_order.index(x) if x in level_order else 999)
        facts.append(ExtractedFact(
            field_name="education_minimum",
            value=min_qual,
            source_text="aggregated",
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=0.7,
            quality=EvidenceQuality.INFERRED,
            is_explicit=False,
        ))

    return facts


def extract_section_text(text: str, heading_patterns: list[str]) -> str:
    """Extract text following a section heading."""
    # Find the first occurrence of any heading
    earliest_pos = len(text)
    matched_heading = None

    for heading in heading_patterns:
        pattern = re.compile(rf"\b{re.escape(heading)}\b", re.IGNORECASE)
        match = pattern.search(text)
        if match and match.start() < earliest_pos:
            earliest_pos = match.end()
            matched_heading = heading

    if matched_heading is None:
        return ""

    # Extract until next major heading or end
    next_heading_pos = len(text)
    for heading in SECTION_HEADINGS:
        if heading.lower() == matched_heading.lower():
            continue
        pattern = re.compile(rf"\n\s*{re.escape(heading)}\b", re.IGNORECASE)
        match = pattern.search(text, earliest_pos)
        if match and match.start() < next_heading_pos:
            next_heading_pos = match.start()

    return text[earliest_pos:next_heading_pos].strip()


def split_into_sections(text: str) -> dict[str, str]:
    """Split JD text into semantic sections based on headings."""
    sections = {}
    full_text = text

    # Find all heading positions
    heading_positions = []
    for heading in SECTION_HEADINGS:
        pattern = re.compile(rf"\n\s*{re.escape(heading)}[:\s]", re.IGNORECASE)
        for match in pattern.finditer(full_text):
            heading_positions.append((match.start(), match.end(), heading))

    # Sort by position
    heading_positions.sort(key=lambda x: x[0])

    # Extract sections
    for i, (start, end, heading) in enumerate(heading_positions):
        section_start = end
        section_end = heading_positions[i + 1][0] if i + 1 < len(heading_positions) else len(full_text)
        section_text = full_text[section_start:section_end].strip()
        if section_text:
            sections[heading.lower()] = section_text

    # If no headings found, treat whole text as "description"
    if not sections and full_text.strip():
        sections["description"] = full_text.strip()

    return sections


# ============================================================
# High-Level Orchestration
# ============================================================

def extract_all_deterministic(text: str, source_url: str = "") -> dict[str, list[ExtractedFact]]:
    """Run all deterministic extractors on the text and return organized facts."""
    sections = split_into_sections(text)

    # Combine all section text for global extraction
    all_text = " ".join(sections.values()) if sections else text

    results = {
        "salary": extract_salary(all_text),
        "experience": extract_experience_years(all_text),
        "work_mode": extract_work_mode(all_text),
        "employment_type": extract_employment_type(all_text),
        "sponsorship": extract_sponsorship(all_text),
        "work_authorization": extract_work_authorization(all_text),
        "location": extract_location(all_text),
        "seniority": extract_seniority(all_text),
        "job_family": extract_job_family(all_text),
        "skills": extract_skills(all_text),
        "education": extract_education(all_text),
    }

    # Add section facts as a flat list
    section_facts = []
    for name, content in sections.items():
        section_facts.append(ExtractedFact(
            field_name="section_text",
            value=content,
            source_text=content[:500],
            source_section=name,
            extraction_method=ExtractionMethod.DETERMINISTIC,
            confidence=1.0,
            quality=EvidenceQuality.EXPLICIT,
            is_explicit=True,
        ))
    results["sections"] = section_facts

    # Add source URL to all facts
    for category_facts in results.values():
        for fact in category_facts:
            fact.source_url = source_url

    return results


def merge_facts_into_bundles(facts_by_category: dict[str, list[ExtractedFact]]) -> dict[str, Any]:
    """Convert extracted facts into structured bundles for schema population."""
    from apps.application_intelligence.context.evidence import EvidenceBundle, ExtractedFact as EvidenceFact

    bundles = {}

    for category, facts in facts_by_category.items():
        bundle = EvidenceBundle()
        for fact in facts:
            # Convert to evidence fact format
            ev_fact = EvidenceFact(
                field_name=fact.field_name,
                value=fact.value,
                source_text=fact.source_text,
                source_section=fact.source_section,
                source_url=fact.source_url,
                extraction_method=fact.extraction_method,
                confidence=fact.confidence,
                quality=fact.quality,
                supporting_span=fact.supporting_span,
                is_explicit=fact.is_explicit,
                inferred_from=fact.inferred_from,
            )
            bundle.add_fact(ev_fact)
        bundles[category] = bundle

    return bundles
