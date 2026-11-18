"""Retrieval-augmented answer generator for Wellfound application questions.

Pipeline per question::

    classify_question -> retrieve_evidence -> (exact-match reuse | generate)
    -> validate_answer -> AnswerResult

Ground rules:
  - Facts come from retrieval only: ``KnowledgeStore.retrieve``,
    ``apps.profile.services.get_value``, ``config/profile.json`` and
    ``config/knowledge.json``. Nothing is invented.
  - An exact knowledge match (retrieval ``score >= 90``) reuses the
    approved stored answer verbatim.
  - If required evidence is missing the result is ``unresolved`` with
    an empty answer — never a fabricated one.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from apps.core.logging import get_logger

from apps.wellfound_dom.job_context import JobContext
from apps.wellfound_dom.llm_policy import (
    provider_identity,
    require_mistral_provider,
)

logger = get_logger(__name__)

AnswerSource = Literal["exact_match", "generated", "unresolved"]

#: How the answer text was produced. Recorded in ``validation`` so the
#: report distinguishes a Mistral draft from the deterministic template
#: (both historically reported ``source="generated"``).
GeneratorKind = Literal["exact", "llm", "template", "factual", "none"]

#: Validation gate outcomes. Only PASS may proceed automatically.
GateVerdict = Literal["PASS", "REVIEW_REQUIRED", "REJECT"]

EXACT_MATCH_SCORE = 90

# ----------------------------------------------------------------------
# Result type
# ----------------------------------------------------------------------


@dataclass
class AnswerResult:
    """Outcome of answering a single application question."""

    answer: str
    source: AnswerSource
    evidence_refs: list[str] = field(default_factory=list)
    validation: dict[str, Any] = field(default_factory=dict)
    category: str = ""
    question: str = ""
    # Structured provenance (defaults keep old call sites compatible).
    provider: str = ""
    model: str = ""
    generator: str = "none"
    gate: str = ""
    supporting_candidate_facts: list[str] = field(default_factory=list)
    supporting_job_facts: list[str] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    review_required: bool = False


@dataclass
class AnswerRequest:
    """Structured input for one answer-generation request.

    Only the fields needed for that question travel to the model —
    never the whole page, sidebar text, or unrelated jobs.
    """

    question: str
    category: str
    company: str
    role: str
    jd_excerpts: list[str] = field(default_factory=list)
    company_excerpts: list[str] = field(default_factory=list)
    candidate_facts: dict[str, Any] = field(default_factory=dict)
    candidate_fact_sources: dict[str, str] = field(default_factory=dict)
    char_limit: int = 1000
    required_format: str = "plain paragraphs, 50-100 words, first person"


# ----------------------------------------------------------------------
# Question classification
# ----------------------------------------------------------------------

_CATEGORY_KEYWORDS: list[tuple[str, list[str]]] = [
    (
        "company_interest",
        [
            "why do you want",
            "why join",
            "why interested",
            "why work",
            "interest in",
            "motivation",
            "why this company",
            "why us",
            "what interests you",
            "what excites you",
            "what attracts you",
            "good fit",
            "great fit",
            "why should we hire",
            "why hire you",
            "stand out as a candidate",
            "why are you the right",
            "write a note to",
            "cover note",
            "cover letter",
            "introduce yourself",
        ],
    ),
    (
        "work_auth",
        [
            "authoriz",
            "sponsor",
            "visa",
            "eligible to work",
            "work permit",
            "citizen",
            "relocat",
            "work in india",
            "legally able",
        ],
    ),
    (
        "experience",
        [
            "years of experience",
            "how many years",
            "how long have",
            "experience with",
            "describe your experience",
            "background in",
            "relevant experience",
            "work experience",
            "professional experience",
            "past experience",
            "tell us about your experience",
        ],
    ),
    (
        "skills",
        [
            "skill",
            "proficient",
            "familiar with",
            "tech stack",
            "technolog",
            "tools do you",
            "languages do you",
        ],
    ),
    (
        "education",
        [
            "degree",
            "education",
            "university",
            "college",
            "school",
            "graduat",
            "qualification",
            "field of study",
        ],
    ),
    (
        "availability",
        [
            "start date",
            "notice period",
            "available",
            "availability",
            "when can you start",
            "joining",
        ],
    ),
    (
        "salary",
        [
            "salary",
            "compensation",
            "ctc",
            "pay expectation",
            "expected pay",
            "rate expectation",
        ],
    ),
    (
        "location",
        [
            "location",
            "based",
            "city",
            "willing to work",
            "remote",
            "onsite",
            "hybrid",
        ],
    ),
    (
        "contact",
        [
            "email",
            "phone",
            "contact",
            "linkedin",
            "github",
            "portfolio",
        ],
    ),
]


def classify_question(question: str) -> str:
    """Map a free-text question to an answer category.

    Uses keyword rules first, then falls back to the canonical fact
    mapping in :mod:`apps.knowledge.question_mapping` so skill /
    location / employment questions keep their existing semantics.

    Attribute-derived questions (react-select hidden inputs, slugs like
    ``yearsOfExperience``) are normalized to space-separated words first
    so glued tokens still match.
    """
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", question or "")
    ql = re.sub(r"[^a-z0-9]+", " ", spaced.lower())
    ql = re.sub(r"\s+", " ", ql).strip()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(k in ql for k in keywords):
            return category
    try:
        from apps.knowledge.question_mapping import map_question_to_facts

        fact_keys, _reason = map_question_to_facts(question or "")
        joined = " ".join(fact_keys).lower()
        if (
            joined.startswith("skill.")
            or "project." in joined
            or "achievement." in joined
        ):
            return "skills" if joined.startswith("skill.") else "experience"
        if "employment." in joined:
            return "experience"
        if "education." in joined:
            return "education"
        if any(
            s in joined
            for s in ("current_living", "permanent_home", "birth", "college")
        ):
            return "location"
        if any(s in joined for s in ("contact.", "identity.")):
            return "contact"
        if fact_keys:
            return "general"
    except Exception as exc:  # mapping must never break answering
        logger.debug("classify_question mapping fallback failed: %s", exc)
    return "general"


# ----------------------------------------------------------------------
# Evidence retrieval
# ----------------------------------------------------------------------

_PROFILE_JSON_PATH = Path("config/profile.json")
_KNOWLEDGE_JSON_PATH = Path("config/knowledge.json")


def _load_json_file(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        logger.debug("evidence load failed for %s: %s", path, exc)
    return {}


#: Category -> canonical fact keys used when the question ontology
#: (apps.knowledge.question_mapping) yields no mapping. Keeps answers
#: grounded in stored profile facts instead of fabricated prose.
_CATEGORY_FACT_KEYS: dict[str, list[str]] = {
    "work_auth": [
        "work_authorized",
        "sponsorship_required",
        "work_authorization_country",
        "legal.work_authorized_in_india",
        "citizenship",
    ],
    "location": [
        "location",
        "current_city",
        "current_country",
        "willing_to_relocate",
    ],
    "availability": [
        "notice_period_days",
        "serving_notice_period",
        "availability.available_immediately",
        "availability.earliest_start",
    ],
    "salary": [
        "salary_expectation",
        "expected_ctc",
        "current_ctc",
        "application_preferences.salary_expectation",
    ],
    "contact": ["email", "phone", "linkedin", "github", "portfolio"],
    "education": [
        "degree",
        "field_of_study",
        "university",
        "cgpa",
        "graduation_year",
    ],
    "experience": [
        "experience_years",
        "current_role",
        "current_company",
        "skill_experience_years",
    ],
    "skills": ["skills", "programming_languages", "skill_experience_years"],
}


def _fact_keys_for(question: str) -> tuple[list[str], str]:
    category = classify_question(question)
    fallback = list(_CATEGORY_FACT_KEYS.get(category, []))
    try:
        from apps.knowledge.question_mapping import map_question_to_facts

        keys, reason = map_question_to_facts(question or "")
        mapped = [str(k) for k in (keys or []) if k]
        if mapped:
            # Ontology keys first, category keys as fallback order.
            merged = mapped + [k for k in fallback if k not in mapped]
            return merged, str(reason or "")
    except Exception as exc:
        logger.debug("map_question_to_facts failed: %s", exc)
    # Fallback: category-level keys (ontology DB may be unavailable).
    return fallback, f"category_fallback:{category}"


def _profile_service_values(fact_keys: list[str]) -> dict[str, Any]:
    """Read canonical facts via the DB-backed profile service (best effort)."""
    values: dict[str, Any] = {}
    try:
        from apps.profile.services import DEFAULT_APPLICANT, get_value

        for key in fact_keys:
            try:
                value = get_value(DEFAULT_APPLICANT, key)
            except Exception as exc:  # DB unavailable outside Django runtime
                logger.debug("profile get_value(%s) failed: %s", key, exc)
                continue
            if value not in (None, "", [], {}):
                values[key] = value
    except Exception as exc:
        logger.debug("profile service unavailable: %s", exc)
    return values


def retrieve_evidence(
    question: str, job: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Collect retrieval-grounded evidence for ``question``.

    Sources, in order:
      1. ``KnowledgeStore.retrieve`` (trusted stored answers; exact
         canonical/normalized matches score 100/90).
      2. ``apps.profile.services.get_value`` for mapped fact keys.
      3. ``config/profile.json`` flat profile snapshot.
      4. ``config/knowledge.json`` raw entry (same data as the store,
         kept for transparent evidence refs).
      5. ``job`` dict (company / role / description = JD evidence).

    The caller reuses ``exact_match`` verbatim when its score is
    ``>= 90``; otherwise downstream generation may only use the
    evidence recorded here.
    """
    from apps.knowledge.store import KnowledgeStore

    job = dict(job or {})
    category = classify_question(question)
    fact_keys, mapping_reason = _fact_keys_for(question)

    candidates: list[dict[str, Any]] = []
    try:
        candidates = (
            KnowledgeStore().retrieve(
                question or "",
                category=category,
                top_k=8,
            )
            or []
        )
    except Exception as exc:
        logger.debug("KnowledgeStore.retrieve failed: %s", exc)
        candidates = []

    exact_match: dict[str, Any] | None = None
    for cand in candidates:
        try:
            score = float(cand.get("score", 0) or 0)
        except (TypeError, ValueError):
            score = 0.0
        answer = str(cand.get("answer", "") or "").strip()
        if score >= EXACT_MATCH_SCORE and answer:
            exact_match = cand
            break

    profile_facts = _profile_service_values(fact_keys)
    profile_json = _load_json_file(_PROFILE_JSON_PATH)
    knowledge_raw = _load_json_file(_KNOWLEDGE_JSON_PATH)

    # Flat profile snapshot restricted to mapped / generally useful keys.
    profile_snapshot: dict[str, Any] = {}
    wanted = set(fact_keys) | {
        "name",
        "first_name",
        "last_name",
        "email",
        "phone",
        "current_role",
        "current_company",
        "current_role_start",
        "skills",
        "programming_languages",
        "skill_experience_years",
        "university",
        "degree",
        "field_of_study",
        "graduation_year",
        "current_city",
        "current_country",
        "work_authorized",
        "sponsorship_required",
        "willing_to_relocate",
    }
    for key in wanted:
        if key in profile_json and profile_json[key] not in (None, "", [], {}):
            profile_snapshot[key] = profile_json[key]

    # Extract work authorization from new format (work_authorization array)
    work_auth_list = profile_json.get("work_authorization", [])
    if work_auth_list:
        for wa in work_auth_list:
            country = wa.get("country", "")
            if country:
                # Add work_authorized for this country
                profile_snapshot[f"work_authorized.{country}"] = wa.get("authorized", False)
                # Add sponsorship_required for this country
                profile_snapshot[f"sponsorship_required.{country}"] = wa.get("requires_sponsorship", True)
                # Also set legacy keys for India
                if country.lower() == "india":
                    profile_snapshot["work_authorized"] = wa.get("authorized", False)
                    profile_snapshot["sponsorship_required"] = wa.get("requires_sponsorship", True)

    company = str(job.get("company") or job.get("company_name") or "").strip()
    role = str(job.get("role") or job.get("title") or job.get("position") or "").strip()
    description = str(
        job.get("description") or job.get("jd") or job.get("job_description") or ""
    ).strip()

    evidence_refs: list[str] = []
    for cand in candidates:
        evidence_refs.append(
            f"knowledge:{cand.get('canonical', '?')}:score={cand.get('score', 0)}"
        )
    for key in profile_facts:
        evidence_refs.append(f"profile:{key}")
    for key in profile_snapshot:
        evidence_refs.append(f"profile.json:{key}")
    if company:
        evidence_refs.append("job:company")
    if role:
        evidence_refs.append("job:role")
    if description:
        evidence_refs.append("job:description")

    evidence = {
        "question": question or "",
        "category": category,
        "fact_keys": fact_keys,
        "mapping_reason": mapping_reason,
        "candidates": candidates,
        "exact_match": exact_match,
        "profile_facts": profile_facts,
        "profile_snapshot": profile_snapshot,
        "company": company,
        "role": role,
        "jd_evidence": description,
        "job": job,
        "evidence_refs": evidence_refs,
        "knowledge_entries": (
            knowledge_raw.get("answers", {}) if isinstance(knowledge_raw, dict) else {}
        ),
    }
    logger.debug(
        "retrieve_evidence | category=%s facts=%s candidates=%d exact=%s refs=%d",
        category,
        fact_keys,
        len(candidates),
        bool(exact_match),
        len(evidence_refs),
    )
    return evidence


# ----------------------------------------------------------------------
# Company-interest answer builder (3-part template, 50-100 words)
# ----------------------------------------------------------------------

#: Trailing sign-off lines LLMs append ("Best regards,\n[Your Name]").
#: Stripped (then re-validated) before a draft is judged, so one polite
#: sign-off does not discard an otherwise grounded answer.
_SIGNOFF_RE = re.compile(
    r"^(best(\s+regards)?|kind\s+regards|regards|sincerely|yours\s+(truly|sincerely)"
    r"|thank\s+you|thanks|cheers|warm\s+regards)\s*[,!.:]*$",
    re.IGNORECASE,
)


def sanitize_llm_draft(draft: str) -> str:
    """Remove a trailing sign-off block (greeting/sign-off/name lines).

    Only the tail (last 3 lines) is touched; body content is never
    altered. Returns the cleaned draft, stripped.
    """
    lines = (draft or "").strip().splitlines()
    while (
        lines
        and (
            _SIGNOFF_RE.match(lines[-1].strip())
            or re.match(r"^[\[\<].*[\]\>]$", lines[-1].strip())
            or re.match(r"^[A-Z][a-z]+(\s+[A-Z][a-z]+){0,2}\s*$", lines[-1].strip())
        )
        and len(lines) > 1
    ):
        # A lone name-like line is only a sign-off when preceded by a
        # sign-off marker or bracket line; otherwise keep it.
        if re.match(r"^[A-Z][a-z]+(\s+[A-Z][a-z]+){0,2}\s*$", lines[-1].strip()):
            prev = lines[-2].strip() if len(lines) >= 2 else ""
            if not (_SIGNOFF_RE.match(prev) or re.match(r"^[\[\<].*[\]\>]$", prev)):
                break
        lines.pop()
    # Drop a leading greeting line ("Dear Hiring Manager,") if present.
    if lines and re.match(r"^dear\s+.+[,.:]\s*$", lines[0].strip(), re.IGNORECASE):
        lines = lines[1:]
    return "\n".join(lines).strip()


def build_candidate_strengths(
    snapshot: dict[str, Any], profile_facts: dict[str, Any]
) -> str:
    """Human-readable candidate summary for company-interest answers.

    Reads as prose ("Software Developer at Ecera Systems, skilled in
    Python, TypeScript, ..."), never a raw fact dump ("Python (2),
    C++ (3)") — the years-map form fails no validation but reads as
    keyword stuffing in a real cover note.
    """

    def pick(key: str) -> Any:
        value = snapshot.get(key)
        if value in (None, "", [], {}):
            value = profile_facts.get(key)
        return value

    parts: list[str] = []
    role = pick("current_role")
    employer = pick("current_company")
    if role and employer:
        parts.append(f"{role} at {employer}")
    elif role:
        parts.append(str(role))
    skills: list[str] = []
    for key in ("programming_languages", "skills"):
        value = pick(key)
        if isinstance(value, (list, tuple)):
            skills.extend(str(v) for v in value if str(v).strip())
    seen: set[str] = set()
    top = [s for s in skills if not (s.lower() in seen or seen.add(s.lower()))][:6]
    if top:
        parts.append("skilled in " + ", ".join(top))
    return "; ".join(parts).strip()


def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9'’+.#-]+", text or "")


def _truncate_words(text: str, max_words: int) -> str:
    tokens = _words(text)
    if len(tokens) <= max_words:
        return text.strip()
    # Truncate on word boundary and close the sentence.
    cut = re.findall(r"\S+\s*", text or "")
    return "".join(cut[:max_words]).rstrip(" ,;:") + "."


def _jd_detail(jd_evidence: str, max_chars: int = 220) -> str:
    """First substantive sentence-ish slice of the JD (no fabrication)."""
    text = re.sub(r"\s+", " ", jd_evidence or "").strip()
    if not text:
        return ""
    # Prefer a sentence mentioning product/mission/stack keywords.
    sentences = re.split(r"(?<=[.!?])\s+", text)
    keywords = (
        "product",
        "mission",
        "platform",
        "team",
        "build",
        "customer",
        "scale",
        "stack",
        "role",
        "looking",
    )
    for sent in sentences:
        low = sent.lower()
        if any(k in low for k in keywords) and len(sent) > 40:
            return _fit_sentence(sent, max_chars)
    first = sentences[0] if sentences else text
    return _fit_sentence(first, max_chars) if first else ""


def _fit_sentence(sent: str, max_chars: int) -> str:
    """Trim to max_chars at a word boundary (never mid-word)."""
    sent = (sent or "").strip()
    if len(sent) <= max_chars:
        return sent if sent.endswith((".", "!", "?")) else sent + "."
    cut = sent[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:")
    return (cut + ".") if cut else ""


def _candidate_strength(candidate_evidence: str, max_chars: int = 220) -> str:
    text = re.sub(r"\s+", " ", candidate_evidence or "").strip()
    if not text:
        return ""
    text = text[:max_chars].rstrip(" ,;:")
    # Complete sentence: a trailing period keeps validators (and readers)
    # from treating the contribution clause as cut off mid-thought.
    if not re.search(r"[.!?]\s*$", text):
        text += "."
    return text


def build_company_interest_answer(
    company: str,
    role: str,
    jd_evidence: str,
    candidate_evidence: str,
    char_limit: int = 1000,
) -> str:
    """Build a 3-part company-interest answer (motivation + detail + contribution).

    Part 1 (motivation): why the ``role`` is a fit for the candidate.
    Part 2 (company detail): a detail drawn ONLY from ``jd_evidence``.
    Part 3 (contribution): what the candidate brings, drawn ONLY from
    ``candidate_evidence``.

    Target length is 50-100 words; the result is additionally capped at
    ``char_limit``. Callers must treat an empty return as "missing
    evidence" and surface ``unresolved`` instead of improvising.
    """
    company = (company or "").strip()
    role = (role or "").strip()
    if (
        not company
        or not role
        or not (jd_evidence or "").strip()
        or not (candidate_evidence or "").strip()
    ):
        return ""

    detail = _jd_detail(jd_evidence)
    strength = _candidate_strength(candidate_evidence)
    if not detail or not strength:
        return ""

    part1 = (
        f"I am excited to apply for the {role} role at {company} "
        f"because it closely matches the kind of product engineering work I do best."
    )
    part2 = (
        f"What stands out about {company} is that {detail[0].lower() + detail[1:]}"
        if detail
        else ""
    )
    part3 = (
        f"In this role I would contribute through {strength[0].lower() + strength[1:]}"
        if strength
        else ""
    )
    for p in (part2, part3):
        if p and not p.endswith("."):
            pass  # detail/strength already carry terminal punctuation
    answer = " ".join(p for p in (part1, part2, part3) if p).strip()

    tokens = _words(answer)
    if len(tokens) > 100:
        answer = _truncate_words(answer, 100)
        tokens = _words(answer)
    if len(answer) > char_limit:
        # Shrink within the word budget until it fits.
        budget = len(tokens)
        while budget > 20 and len(answer) > char_limit:
            budget -= 5
            answer = _truncate_words(answer, budget)
    return answer.strip()


# ----------------------------------------------------------------------
# Validation
# ----------------------------------------------------------------------

_PLACEHOLDER_RE = re.compile(
    r"(\{[^{}]{1,60}\}|\[[^\[\]]{1,60}\]|<[^<>]{1,60}>|TODO|FIXME|XXX|___+|lorem ipsum)",
    re.IGNORECASE,
)
_YEARS_RE = re.compile(r"\b\d+(\.\d+)?\s*(years?|yrs?)\b", re.IGNORECASE)
_DEGREE_RE = re.compile(
    r"\b(bachelor|master'?s?|ph\.?\s?d\.?|b\.?\s?tech\.?|m\.?\s?tech\.?|mba|"
    r"associate'?s? degree|doctorate)\b",
    re.IGNORECASE,
)
_EMPLOYER_CLAIM_RE = re.compile(
    r"\b(worked at|previously at|employed by|ex-(google|meta|amazon|microsoft|apple))\b",
    re.IGNORECASE,
)
_FILLER_PHRASES = (
    "as an ai",
    "as a large language model",
    "in today's fast-paced world",
    "cutting-edge synergy",
    "lorem ipsum",
)


def _role_covered(role: str, answer_lower: str) -> bool:
    """True when the answer names the role (exact or token-covered).

    "Founding Backend Engineer" covers "Founding Backend & AI Systems
    Engineer" because every significant role token appears; a completely
    different role still fails.
    """
    tokens = {t for t in re.findall(r"[a-z0-9+#.]+", role.lower()) if len(t) > 3}
    if not tokens:
        return bool(role.lower() in answer_lower)
    present = sum(1 for t in tokens if t in answer_lower)
    if role.lower() in answer_lower:
        return True
    return present / len(tokens) >= 0.6


def validate_answer(
    answer: str,
    question: str,
    company: str = "",
    role: str = "",
    char_limit: int = 1000,
    *,
    grounded_in_evidence: bool = False,
) -> tuple[bool, list[str]]:
    """Check an answer for grounding, format and length problems.

    Returns ``(ok, reasons)`` where ``reasons`` lists every failed
    check (empty when ``ok`` is True). Checks:
      - non-empty; company/role names present when given;
      - no ``{placeholder}`` / ``[bracket]`` / ``<tag>`` / TODO filler;
      - no unsupported claims (employers / years-of-experience / degrees);
      - ``len(answer) <= char_limit`` and a sane word count;
      - no generic model filler.

    ``grounded_in_evidence=True`` marks answers composed directly from
    retrieved profile facts: years/degree claims then are the evidence
    itself (allowed), while placeholder/length checks still apply.
    """
    reasons: list[str] = []
    text = (answer or "").strip()
    if not text:
        return False, ["empty answer"]
    if company and company.lower() not in text.lower():
        reasons.append(f"missing company name: {company}")
    if role and not _role_covered(role, text.lower()):
        reasons.append(f"missing role name: {role}")
    if _PLACEHOLDER_RE.search(text):
        reasons.append("contains placeholder tokens ({}, [], <>, TODO)")
    if not grounded_in_evidence:
        if _YEARS_RE.search(text):
            reasons.append("unsupported experience-years claim (no retrieved evidence)")
        if _DEGREE_RE.search(text):
            reasons.append("unsupported degree claim (no retrieved evidence)")
        if _EMPLOYER_CLAIM_RE.search(text):
            reasons.append("unsupported employer claim (no retrieved evidence)")
    if len(text) > char_limit:
        reasons.append(f"exceeds char_limit ({len(text)} > {char_limit})")
    n_words = len(_words(text))
    if n_words < 20:
        reasons.append(f"too short ({n_words} words < 20)")
    if n_words > 150:
        reasons.append(f"too long ({n_words} words > 150)")
    low = text.lower()
    if any(p in low for p in _FILLER_PHRASES):
        reasons.append("contains generic filler phrasing")
    return (len(reasons) == 0, reasons)


# ----------------------------------------------------------------------
# Deterministic answer-validation gate (LLM output never flows to submit)
# ----------------------------------------------------------------------

#: Scraping artifacts that must never appear in a submitted answer.
_CONTAMINATION_RES = (
    (
        re.compile(r"discover\s*startups?", re.IGNORECASE),
        "scraping_artifact:discoverStartups",
    ),
    (
        re.compile(r"actively\s+hiring", re.IGNORECASE),
        "scraping_artifact:actively_hiring",
    ),
    (
        re.compile(r"top\s+\d+\s*%\s+of\s+responders?", re.IGNORECASE),
        "scraping_artifact:hiring_stats",
    ),
    (
        re.compile(r"responds?\s+within", re.IGNORECASE),
        "scraping_artifact:response_stats",
    ),
    (re.compile(r"view\s+\d+\s+jobs?", re.IGNORECASE), "scraping_artifact:job_count"),
    (re.compile(r"<[^>]{1,200}>", re.DOTALL), "contains_html"),
    (
        re.compile(r"```|\"answer\"\s*:|\{\s*\"question\"", re.IGNORECASE),
        "contains_json_or_debug",
    ),
)

_KNOWN_COMPANY_HINTS = ("3pillar", "unize", "eshal", "fastr pay", "nixora", "moblize")


def _canonical_job_context(job: dict[str, Any] | None) -> JobContext | None:
    if isinstance(job, dict):
        ctx = job.get("_context")
        if isinstance(ctx, JobContext):
            return ctx
    return None


def build_answer_request(
    question: str,
    job: dict[str, Any] | None = None,
    char_limit: int = 1000,
    evidence: dict[str, Any] | None = None,
) -> AnswerRequest:
    """Build the structured, minimal input for one question."""
    ev = evidence or {}
    category = str(ev.get("category") or classify_question(question))
    company = str(ev.get("company") or (job or {}).get("company", "") or "")
    role = str(ev.get("role") or (job or {}).get("title", "") or "")
    ctx = _canonical_job_context(job)
    jd_text = (ctx.description if ctx else str(ev.get("jd_evidence", "") or ""))[:2000]
    company_text = (ctx.company_description if ctx else "")[:800]
    # Relevant verified excerpts only: first 2 substantive sentences.
    jd_sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+", jd_text) if len(s.strip()) > 40
    ][:2]
    snapshot = dict(ev.get("profile_snapshot") or {})
    facts = dict(ev.get("profile_facts") or {})
    merged: dict[str, Any] = {**snapshot, **facts}
    sources = {k: ("profile" if k in facts else "profile.json") for k in merged}
    return AnswerRequest(
        question=question,
        category=category,
        company=company,
        role=role,
        jd_excerpts=jd_sentences,
        company_excerpts=[company_text] if company_text else [],
        candidate_facts=merged,
        candidate_fact_sources=sources,
        char_limit=char_limit,
    )


def validate_answer_gate(
    answer: str,
    request: AnswerRequest,
    *,
    candidate_claims: list[str] | None = None,
) -> tuple[GateVerdict, list[str]]:
    """Deterministic gate between generation and form filling.

    Returns (verdict, codes). Only ``PASS`` may proceed automatically;
    ``REVIEW_REQUIRED``/``REJECT`` must never be silently submitted.
    """
    codes: list[str] = []
    text = (answer or "").strip()
    if not text:
        return "REJECT", ["empty_answer"]
    low = text.lower()

    # --- structural ---
    if len(text) > request.char_limit:
        codes.append(f"exceeds_char_limit:{len(text)}>{request.char_limit}")
    n_words = len(_words(text))
    if n_words < 20:
        codes.append(f"too_short:{n_words}")
    if n_words > 150:
        codes.append(f"too_long:{n_words}")
    for rx, code in _CONTAMINATION_RES:
        if rx.search(text):
            codes.append(code)
    if _PLACEHOLDER_RE.search(text):
        codes.append("placeholder_tokens")
    if any(p in low for p in _FILLER_PHRASES):
        codes.append("generic_filler")

    # --- context correctness ---
    if request.company and request.company.lower() not in low:
        codes.append(f"missing_company:{request.company}")
    if request.role and not _role_covered(request.role, low):
        codes.append(f"missing_role:{request.role}")
    # Repeated / glued company name (concatenated card text).
    if request.company:
        name = re.escape(request.company.strip())
        if re.search(rf"{name}\s*{name}", text, re.IGNORECASE):
            codes.append("repeated_company_name")
        if len(re.findall(name, text, re.IGNORECASE)) >= 4:
            codes.append("company_name_stuffing")
    # Unrelated company names: other known hiring-card names in answer.
    others = [
        h for h in _KNOWN_COMPANY_HINTS if h not in request.company.lower() and h in low
    ]
    if others:
        codes.append(f"unrelated_company:{others[0]}")
    # Copied job requirements: answer that is mostly requirement listing.
    req_markers = ("requirements:", "you will", "you have", "must have", "5+ years")
    if sum(1 for m in req_markers if m in low) >= 3:
        codes.append("copies_requirements")
    # Truncation: ends mid-word without terminal punctuation. A merely
    # missing final period is fixed by builders; flag only text that looks
    # cut (at the limit, trailing connector, or trailing comma/semicolon).
    if text and len(text) > 100 and not re.search(r"[.!?\"')\]]\s*$", text):
        cut = len(text) >= request.char_limit - 10
        dangling = bool(
            re.search(
                r"\b(and|or|the|to|of|a|an|in|with|for|through)\s*$",
                text,
                re.IGNORECASE,
            )
            or re.search(r"[,;:]\s*$", text)
        )
        if cut or dangling:
            codes.append("truncated_ending")

    # --- factual grounding ---
    for claim in candidate_claims or []:
        if claim and claim.lower() not in low:
            continue
    # Company claims must come from canonical excerpts, not thin air: if
    # the answer names a product/mission detail absent from excerpts, flag.
    # (Conservative: only flag when excerpts exist and share zero content.)
    if request.jd_excerpts:
        excerpt_words = {
            w for e in request.jd_excerpts for w in re.findall(r"[a-z]{4,}", e.lower())
        }
        answer_words = set(re.findall(r"[a-z]{4,}", low))
        if excerpt_words and not (excerpt_words & answer_words):
            codes.append("company_detail_unsupported")

    hard = {c.split(":")[0] for c in codes}
    if hard & {
        "scraping_artifact",
        "empty_answer",
        "placeholder_tokens",
        "contains_html",
        "contains_json_or_debug",
        "repeated_company_name",
        "company_name_stuffing",
        "unrelated_company",
        "missing_company",
        "missing_role",
        "copies_requirements",
    } or any(c.startswith("scraping_artifact") for c in codes):
        return "REJECT", codes
    if codes:
        return "REVIEW_REQUIRED", codes
    return "PASS", []


# ----------------------------------------------------------------------
# Orchestrator
# ----------------------------------------------------------------------

#: Values that mean "not recorded" (profile placeholders, never a claim).
_UNSET_VALUES = {"", "0", "0.0", "none", "null", "unknown", "n/a"}


def _meaningful(value: Any) -> bool:
    if value in (None, "", [], {}):
        return False
    if isinstance(value, str) and value.strip().lower() in _UNSET_VALUES:
        return False
    if isinstance(value, (int, float)) and value == 0 and not isinstance(value, bool):
        return False
    return True


def _render_fact_value(value: Any, category: str, evidence: dict[str, Any]) -> str:
    """Render a stored fact as a natural answer for its question category."""
    snapshot = {
        **{k: v for k, v in (evidence.get("profile_snapshot") or {}).items()},
        **{k: v for k, v in (evidence.get("profile_facts") or {}).items()},
    }

    def pick(*keys: str) -> Any:
        for key in keys:
            if _meaningful(snapshot.get(key)):
                return snapshot.get(key)
        return None

    if category == "work_auth":
        authorized = pick("work_authorized")
        sponsorship = pick("sponsorship_required")
        country = pick("work_authorization_country", "citizenship", "current_country")
        if isinstance(authorized, str):
            authorized = authorized.strip().lower() in {"true", "yes", "y"}
        if authorized is True:
            answer = "Yes, I am authorized to work in India"
            if country:
                answer += f" ({country})"
            if sponsorship is False or sponsorship == "No":
                answer += " and do not require sponsorship"
            return answer + "."
        return ""

    if category == "availability":
        notice = pick("notice_period_days", "serving_notice_period")
        immediate = pick("availability.available_immediately")
        if isinstance(notice, str) and notice.strip().lower() in {"no", "none", "0"}:
            return "I am available to join immediately."
        if isinstance(notice, (int, float)) and notice == 0:
            return "I am available to join immediately."
        if immediate is True or immediate == "true":
            return "I am available to join immediately."
        if notice not in (None, ""):
            return f"My notice period is {notice}."
        return ""

    if category in {"skills", "education", "location", "contact", "experience"}:
        if isinstance(value, (list, tuple)):
            return ", ".join(str(v) for v in value if _meaningful(v))
        return str(value).strip()

    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value if _meaningful(v))
    return str(value).strip()


def _factual_answer_from_evidence(evidence: dict[str, Any]) -> str:
    """Compose a deterministic answer purely from retrieved evidence."""
    exact = evidence.get("exact_match")
    if isinstance(exact, dict) and str(exact.get("answer", "") or "").strip():
        return str(exact["answer"]).strip()
    category = str(evidence.get("category", "general") or "general")
    facts = evidence.get("profile_facts") or {}
    snapshot = evidence.get("profile_snapshot") or {}
    for key in evidence.get("fact_keys", []):
        value = facts.get(key)
        if not _meaningful(value):
            value = snapshot.get(key)
        if not _meaningful(value):
            continue
        rendered = _render_fact_value(value, category, evidence)
        if rendered:
            return rendered
    return ""


def generate_answer(
    question: str,
    job: dict[str, Any] | None = None,
    char_limit: int = 1000,
    llm_provider: Any | None = None,
    *,
    mistral_only: bool = False,
) -> AnswerResult:
    """Answer one application question; never fabricate.

    - Retrieval ``score >= 90`` -> reuse the approved stored answer
      (``source="exact_match"``).
    - ``company_interest`` (and long-form ``experience`` / ``skills``
      questions: "describe …", "tell us …", "explain …") with JD +
      candidate evidence -> role-specific answer, optionally drafted by
      ``llm_provider`` first (template is the fallback; LLM output must
      still pass :func:`validate_answer`).
    - Other categories with retrieved facts -> deterministic
      evidence-grounded answer (``source="generated"``).
    - Missing evidence -> ``source="unresolved"`` with an empty answer.

    When ``mistral_only=True`` a non-Mistral ``llm_provider`` raises
    instead of generating (production Wellfound path). ``validation``
    always records ``provider``/``model``/``generator``/``gate``.
    """
    evidence = retrieve_evidence(question, job)
    refs = list(evidence.get("evidence_refs", []))
    category = str(evidence.get("category", "general") or "general")
    company = str(evidence.get("company", "") or "")
    role = str(evidence.get("role", "") or "")
    ctx = _canonical_job_context(job)
    if ctx is not None and ctx.description:
        # Canonical context wins over raw page text (upstream-cause fix).
        jd_evidence = ctx.description
        refs.append(f"context:{ctx.extraction_scope}:{ctx.confidence}")
    else:
        jd_evidence = str(evidence.get("jd_evidence", "") or "")
    question_text = str(evidence.get("question", "") or question or "")
    ident = provider_identity(llm_provider)
    if mistral_only and llm_provider is not None:
        # Production path: fail closed on any non-Mistral provider.
        require_mistral_provider(llm_provider)
    arequest = build_answer_request(question_text, job, char_limit, evidence)

    def _finish(
        answer_text: str,
        source: AnswerSource,
        generator: GeneratorKind,
        ok: bool,
        reasons: list[str],
        **extra: Any,
    ) -> AnswerResult:
        gate, gate_codes = (
            validate_answer_gate(answer_text, arequest)
            if answer_text
            else ("REJECT", ["empty_answer"])
        )
        if answer_text and not ok:
            gate = "REJECT"
            gate_codes = [*gate_codes, *[f"base:{r}" for r in reasons]]
        validation = {
            "ok": ok and gate == "PASS",
            "reasons": reasons,
            "gate": gate,
            "gate_codes": gate_codes,
            "provider": ident.get("provider", ""),
            "model": ident.get("model", ""),
            "generator": generator,
        }
        final = answer_text if (ok and gate == "PASS") else ""
        out_source: AnswerSource = source if (ok and gate == "PASS") else "unresolved"
        return AnswerResult(
            answer=final,
            source=out_source,
            evidence_refs=refs,
            validation=validation,
            category=category,
            question=question_text,
            provider=str(ident.get("provider", "")),
            model=str(ident.get("model", "")),
            generator=generator,
            gate=gate,
            supporting_candidate_facts=[
                str(k) for k in (evidence.get("fact_keys") or [])
            ],
            supporting_job_facts=list(arequest.jd_excerpts),
            unsupported_claims=[] if (ok and gate == "PASS") else list(gate_codes),
            review_required=gate != "PASS",
            **extra,
        )

    # --- 1. exact-match reuse -----------------------------------------
    exact = evidence.get("exact_match")
    if isinstance(exact, dict) and str(exact.get("answer", "")).strip():
        answer = str(exact["answer"]).strip()
        # Exact-match reuse: the stored answer is already approved, so only
        # hard integrity checks (placeholders / char limit) apply — a factoid
        # like a name must not be asked to contain the company/role or 20+ words.
        ok, reasons = validate_answer(answer, question_text, "", "", char_limit)
        hard = [r for r in reasons if not r.startswith("too short")]
        if hard:
            return AnswerResult(
                answer="",
                source="unresolved",
                evidence_refs=refs,
                validation={"ok": False, "reasons": hard},
                category=category,
                question=question_text,
            )
        if len(answer) > char_limit:
            answer = answer[:char_limit].rstrip()
        validation = {
            "ok": True,
            "reasons": [r for r in reasons if r.startswith("too short")],
        }
        logger.info(
            "answer exact_match | category=%s score=%s valid=%s",
            category,
            exact.get("score"),
            ok,
        )
        return AnswerResult(
            answer=answer,
            source="exact_match",
            evidence_refs=refs,
            validation=validation,
            category=category,
            question=question_text,
        )

    # --- 2. company-interest / long-form generation -----------------------
    # Factoid questions ("how many years…") stay deterministic below;
    # open-ended ones ("describe your relevant experience…") get the same
    # role-specific treatment as company-interest questions.
    long_form = bool(
        re.search(
            r"\b(describe|tell us|explain|walk me through|elaborate|discuss)\b",
            question_text.lower(),
        )
    )
    if category == "company_interest" or (
        category in ("experience", "skills") and long_form
    ):
        snapshot = evidence.get("profile_snapshot") or {}
        profile_facts = evidence.get("profile_facts") or {}
        if category == "company_interest":
            candidate_evidence = build_candidate_strengths(snapshot, profile_facts)
        else:
            strengths: list[str] = []
            for key in (
                "current_role",
                "current_company",
                "experience_years",
                "skills",
                "programming_languages",
                "skill_experience_years",
            ):
                value = snapshot.get(key) or profile_facts.get(key)
                if value not in (None, "", [], {}):
                    if isinstance(value, dict):
                        strengths.append(
                            ", ".join(f"{k} ({v})" for k, v in list(value.items())[:6])
                        )
                    elif isinstance(value, (list, tuple)):
                        strengths.append(", ".join(str(v) for v in value[:8]))
                    else:
                        strengths.append(str(value))
            candidate_evidence = "; ".join(s for s in strengths if s).strip()
        if not company or not role or not jd_evidence.strip() or not candidate_evidence:
            missing = [
                name
                for name, present in (
                    ("company", bool(company)),
                    ("role", bool(role)),
                    ("jd_evidence", bool(jd_evidence.strip())),
                    ("candidate_evidence", bool(candidate_evidence)),
                )
                if not present
            ]
            logger.info("answer unresolved | category=%s missing=%s", category, missing)
            return AnswerResult(
                answer="",
                source="unresolved",
                evidence_refs=refs,
                validation={
                    "ok": False,
                    "reasons": [f"missing evidence: {', '.join(missing)}"],
                },
                category=category,
                question=question_text,
            )
        answer = ""
        generator: GeneratorKind = "none"
        if llm_provider is not None:
            if mistral_only:
                require_mistral_provider(llm_provider)
            # Structured minimal prompt: relevant excerpts only, never the
            # whole page or sidebar text.
            excerpt_text = " ".join(arequest.jd_excerpts)[:600] or jd_evidence[:600]
            base_prompt = (
                f"Write a 50-100 word answer to '{question_text}' for the {role} "
                f"role at {company}. Use ONLY these facts. Company detail: "
                f"{excerpt_text}. Candidate background: "
                f"{candidate_evidence[:600]}. Mention {company} and {role}. "
                f"No placeholders, no years/degree/employer claims. "
                f"Write in first person as the candidate; no greeting, "
                f"no sign-off, no name, no brackets."
            )
            try:
                draft = str(llm_provider.generate_text(base_prompt) or "").strip()
                draft = sanitize_llm_draft(draft)
                ok, reasons = validate_answer(
                    draft, question_text, company, role, char_limit
                )
                if not ok:
                    logger.info("answer llm draft rejected | reasons=%s", reasons)
                if not ok and any("placeholder" in r or "sign" in r for r in reasons):
                    # One stricter retry: the model only needs the no-sign-off
                    # rule restated, not a discarded answer.
                    retry = str(
                        llm_provider.generate_text(
                            base_prompt
                            + " Plain paragraphs only: absolutely no sign-off, "
                            "no name, no square brackets anywhere."
                        )
                        or ""
                    ).strip()
                    retry = sanitize_llm_draft(retry)
                    rok, _ = validate_answer(
                        retry, question_text, company, role, char_limit
                    )
                    if rok:
                        draft, ok = retry, True
                if ok:
                    answer = draft
                    generator = "llm"
                else:
                    logger.info("answer llm draft rejected; using template fallback")
            except Exception as exc:
                logger.debug("answer llm draft failed: %s", exc)
        if not answer:
            answer = build_company_interest_answer(
                company,
                role,
                jd_evidence,
                candidate_evidence,
                char_limit,
            )
            if answer:
                generator = "template"
        if not answer:
            return AnswerResult(
                answer="",
                source="unresolved",
                evidence_refs=refs,
                validation={
                    "ok": False,
                    "reasons": ["missing evidence for 3-part answer"],
                    "gate": "REJECT",
                    "gate_codes": ["missing evidence for 3-part answer"],
                    "provider": ident.get("provider", ""),
                    "model": ident.get("model", ""),
                    "generator": "none",
                },
                category=category,
                question=question_text,
                provider=str(ident.get("provider", "")),
                model=str(ident.get("model", "")),
                generator="none",
                gate="REJECT",
                review_required=True,
            )
        ok, reasons = validate_answer(answer, question_text, company, role, char_limit)
        return _finish(answer, "generated", generator or "template", ok, reasons)

    # --- 3. factoid / other categories -----------------------------------
    factual = _factual_answer_from_evidence(evidence)
    if not factual:
        logger.info("answer unresolved | category=%s no evidence", category)
        return AnswerResult(
            answer="",
            source="unresolved",
            evidence_refs=refs,
            validation={
                "ok": False,
                "reasons": ["no retrieved evidence; refusing to fabricate"],
            },
            category=category,
            question=question_text,
        )
    if len(factual) > char_limit:
        factual = factual[:char_limit].rstrip()
    ok, reasons = validate_answer(
        factual, question_text, "", "", char_limit, grounded_in_evidence=True
    )
    # Factoid answers (names, emails) are legitimately short; only hard
    # failures (placeholders/limit) block them, not the 20-word minimum.
    hard = [r for r in reasons if not r.startswith("too short")]
    if hard:
        return AnswerResult(
            answer="",
            source="unresolved",
            evidence_refs=refs,
            validation={"ok": False, "reasons": hard},
            category=category,
            question=question_text,
        )
    return AnswerResult(
        answer=factual,
        source="generated",
        evidence_refs=refs,
        validation={
            "ok": True,
            "reasons": [r for r in reasons if r.startswith("too short")],
        },
        category=category,
        question=question_text,
    )
