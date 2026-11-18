"""LLM Prompts for Job Intelligence Engine - Context Extraction.

These prompts are used by the LLM fallback extractor for fields
that deterministic extraction cannot reliably capture.
"""

from __future__ import annotations


# ============================================================
# System Prompts
# ============================================================

JOB_CONTEXT_SYSTEM_PROMPT = """You are a precise job posting analyzer. Your task is to extract structured information from job postings.

RULES:
1. ONLY extract information EXPLICITLY stated in the job posting
2. NEVER infer, assume, or hallucinate information
3. If information is not mentioned, return null
4. Return valid JSON only - no explanations, no markdown
5. Be precise and concise
6. For lists, return arrays of strings
7. For structured fields, return objects with the specified schema"""


# ============================================================
# Extraction Prompts
# ============================================================

COMPANY_DESCRIPTION_PROMPT = """Extract the company description from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "company_description": "string or null",
  "company_mission": "string or null",
  "company_values": ["string"] or null,
  "industry": "string or null",
  "company_size": "string or null"
}

Only include information explicitly stated in the posting. If the posting doesn't contain a company description section, return null for company_description."""


RESPONSIBILITIES_PROMPT = """Extract the key responsibilities from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "responsibilities": ["string"] or null,
  "day_to_day": ["string"] or null,
  "key_projects": ["string"] or null
}

Only include responsibilities explicitly listed in the posting. Each item should be a specific responsibility, not a generic statement."""


QUALIFICATIONS_PROMPT = """Extract the qualifications from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "required_qualifications": ["string"] or null,
  "preferred_qualifications": ["string"] or null,
  "must_have": ["string"] or null,
  "nice_to_have": ["string"] or null
}

Distinguish clearly between required (must-have) and preferred (nice-to-have) qualifications. Only include what's explicitly stated."""


TECHNICAL_SKILLS_PROMPT = """Extract the technical skills and technologies from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "required_skills": [
    {"name": "string", "category": "string", "years_experience": "number or null", "proficiency": "string or null"}
  ] or null,
  "preferred_skills": [
    {"name": "string", "category": "string", "years_experience": "number or null", "proficiency": "string or null"}
  ] or null
}

Categories: programming_language, framework, database, cloud_platform, infrastructure, devops, architecture, tools, methodology, other
Only include skills explicitly mentioned. If years of experience is specified for a skill, include it."""


SPONSORSHIP_DETAILS_PROMPT = """Extract visa sponsorship and work authorization details from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "sponsorship_status": "explicitly_available|explicitly_unavailable|case_by_case|not_mentioned",
  "sponsorship_details": "string or null",
  "visa_types": ["string"] or null,
  "work_authorization_requirements": ["string"] or null,
  "citizenship_requirements": "string or null",
  "visa_transfer_accepted": "boolean or null"
}

Only include information explicitly stated. If sponsorship is not mentioned at all, use "not_mentioned"."""


BENEFITS_PROMPT = """Extract the benefits and compensation details from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "benefits": ["string"] or null,
  "perks": ["string"] or null,
  "bonus_details": "string or null",
  "equity_details": "string or null",
  "retirement": "string or null",
  "health_insurance": "string or null",
  "pto_policy": "string or null",
  "other_compensation": "string or null"
}

Only include benefits explicitly listed in the posting."""


WORK_MODE_DETAILS_PROMPT = """Extract work arrangement and location details from this job posting.

JOB POSTING:
{job_text}

Return JSON with this schema:
{
  "work_mode": "remote|hybrid|onsite|flexible|unknown",
  "remote_eligibility": "worldwide|specific_countries|specific_region|same_country|same_timezone|not_disclosed|not_applicable",
  "remote_geographic_scope": "string or null",
  "timezone_requirements": "string or null",
  "office_locations": ["string"] or null,
  "relocation_assistance": "string or null",
  "travel_requirements": "string or null",
  "onsite_attendance": "string or null"
}

Only include information explicitly stated. If work mode is not mentioned, use "unknown"."""


# ============================================================
# Composite Prompt for Gap Filling
# ============================================================

GAP_FILLING_PROMPT_TEMPLATE = """Extract the following missing information from this job posting. Return JSON only.

JOB POSTING:
{job_text}

MISSING FIELDS TO EXTRACT:
{missing_fields}

REQUIREMENTS:
- Only extract information EXPLICITLY stated in the job posting
- If information is not mentioned, use null
- Do not infer or assume
- Return valid JSON with these exact keys: {field_keys}
- Each value should match the expected type

JSON:"""


# ============================================================
# Prompt Builder Functions
# ============================================================

def build_gap_filling_prompt(job_text: str, gaps: list[str]) -> str:
    """Build a gap-filling prompt for the LLM."""

    field_descriptions = {
        "company_description": "Company description, mission, values, industry (string)",
        "responsibilities": "Key responsibilities and day-to-day tasks (array of strings)",
        "qualifications": "Required and preferred qualifications (object with required_qualifications, preferred_qualifications arrays)",
        "technical_skills": "Specific technologies, frameworks, tools required (object with required_skills, preferred_skills arrays)",
        "sponsorship_details": "Visa sponsorship details, eligibility, process (object with sponsorship_status, sponsorship_details, visa_types)",
        "benefits": "Benefits, perks, compensation details beyond salary (object with benefits, perks, bonus_details, equity_details)",
        "work_mode_details": "Remote/hybrid/onsite specifics, timezone requirements (object with work_mode, remote_eligibility, timezone_requirements)",
    }

    missing_list = "\n".join(f"- {g}: {field_descriptions.get(g, g)}" for g in gaps)
    field_keys = ", ".join(gaps)

    return GAP_FILLING_PROMPT_TEMPLATE.format(
        job_text=job_text[:8000],
        missing_fields=missing_list,
        field_keys=field_keys,
    )


def get_system_prompt() -> str:
    """Get the system prompt for job context extraction."""
    return JOB_CONTEXT_SYSTEM_PROMPT


# ============================================================
# Prompt Registry
# ============================================================

PROMPT_REGISTRY = {
    "company_description": COMPANY_DESCRIPTION_PROMPT,
    "responsibilities": RESPONSIBILITIES_PROMPT,
    "qualifications": QUALIFICATIONS_PROMPT,
    "technical_skills": TECHNICAL_SKILLS_PROMPT,
    "sponsorship_details": SPONSORSHIP_DETAILS_PROMPT,
    "benefits": BENEFITS_PROMPT,
    "work_mode_details": WORK_MODE_DETAILS_PROMPT,
}


def get_prompt(field_name: str) -> str | None:
    """Get a specific prompt by field name."""
    return PROMPT_REGISTRY.get(field_name)
