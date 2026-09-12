"""Candidate Truth, Answering Policy & Knowledge Architecture contract.

Implements §§5-14, 17-19, 25-27 of the operating contract:

- AnswerMode (AUTO_FILL / VERIFY / ASK_USER / JOB_CONTEXT / DO_NOT_ANSWER)
- Evidence hierarchy + confidence policy
- Answer provenance model
- Contradiction detection (semantic, not string-based)
- Pre-submission safety gate
- Sensitive / legal routing
- No-experience policy
- Location / date / project policies (helpers)

This module is deterministic and has no LLM dependency.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AnswerMode(str, Enum):
    AUTO_FILL = "AUTO_FILL"
    VERIFY = "VERIFY"
    ASK_USER = "ASK_USER"
    JOB_CONTEXT = "JOB_CONTEXT"
    DO_NOT_ANSWER = "DO_NOT_ANSWER"


class AnswerStatus(str, Enum):
    UNANSWERED = "unanswered"
    ANSWERED = "answered"
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    JOB_CONTEXT = "job_context"
    USER_REQUIRED = "user_required"
    DISMISSED = "dismissed"


class ApplicationFieldStatus(str, Enum):
    PENDING = "pending"
    RESOLVED = "resolved"
    NEEDS_REVIEW = "needs_review"
    READY_TO_SUBMIT = "ready_to_submit"
    SUBMITTED = "submitted"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Confidence policy (§14)
# ---------------------------------------------------------------------------

CONFIDENCE_USER_FACT = 1.00
CONFIDENCE_CV_FACT = 0.95
CONFIDENCE_DERIVED = 0.85
CONFIDENCE_SEMANTIC = 0.70

AUTO_SUBMIT_FACTUAL_THRESHOLD = 0.95
AUTO_SUBMIT_DERIVED_THRESHOLD = 0.90


def confidence_for_source(source: str) -> float:
    mapping = {
        "user": 1.00,
        "cv": 0.95,
        "verified_profile": 0.95,
        "verified_knowledge": 0.95,
        "application": 0.90,
        "deterministic_derivation": 0.85,
        "knowledge_base": 0.80,
        "job_context_generation": 0.92,
        "llm": 0.60,
        "llm_inference": 0.60,
        "system": 0.50,
    }
    return mapping.get(str(source), 0.0)


def may_auto_submit(confidence: float, *, derived_or_contextual: bool = False,
                    has_contradiction: bool = False,
                    is_sensitive: bool = False) -> bool:
    """§14 auto-submit threshold."""
    if has_contradiction or is_sensitive:
        return False
    if confidence < CONFIDENCE_SEMANTIC:
        return False
    if derived_or_contextual:
        return confidence >= AUTO_SUBMIT_DERIVED_THRESHOLD
    return confidence >= AUTO_SUBMIT_FACTUAL_THRESHOLD


# ---------------------------------------------------------------------------
# Provenance (§17)
# ---------------------------------------------------------------------------

@dataclass
class AnswerProvenance:
    answer: str
    source: str
    fact_ids: list[int] = field(default_factory=list)
    fact_keys: list[str] = field(default_factory=list)
    confidence: float = 0.0
    reason: str = ""
    answer_mode: AnswerMode = AnswerMode.VERIFY
    application_id: int | None = None
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "source": self.source,
            "fact_ids": list(self.fact_ids),
            "fact_keys": list(self.fact_keys),
            "confidence": self.confidence,
            "reason": self.reason,
            "answer_mode": self.answer_mode.value,
            "application_id": self.application_id,
            "warnings": list(self.warnings),
        }


# ---------------------------------------------------------------------------
# Sensitive / legal policy (§7)
# ---------------------------------------------------------------------------

SENSITIVE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\brace\b|\bethnicity\b", "race/ethnicity"),
    (r"\breligion\b|\breligious\b", "religion"),
    (r"\bveteran\b", "veteran status"),
    (r"\bdisabilit|\baccommodat|\bwdot\b.*eligib", "disability/accommodation"),
    (r"\bcriminal\b|\bfelon|\bconvict|\barrest\b", "criminal record"),
    (r"\bsecurity clearance\b", "security clearance"),
    (r"\bh-?1b\b", "H-1B history"),
    (r"\bvisa\b.*\bstatus\b|\bvisa status\b|\bcitizenship\b.*status", "visa/citizenship status"),
    (r"\bwork authorization\b|\bauthoriz.*work\b|\bright to work\b|\beligible to work\b", "work authorization"),
    (r"\bconsent\b|\battest|\bcertif.*true|\bdeclare\b|\bbackground.?check\b|\bconflict.?of.?interest\b", "legal attestation/consent"),
    (r"\breference\b", "references"),
    (r"\brelative.*compan|\bfriend.*compan|\bknow.*employee|\brelationship.*employee", "company relationships"),
    (r"\bgender\b|\bpronoun\b", "gender"),
)

# Work authorization is VERIFY (derivable for India) not ASK_USER, per
# existing behavior — but visa/citizenship details beyond that are ASK_USER.
VERIFY_ALLOWLIST = (
    "work authorization",
)


def detect_sensitive(question: str) -> str | None:
    q = question.lower()
    for pattern, label in SENSITIVE_PATTERNS:
        if re.search(pattern, q):
            if label == "work authorization":
                # Authorization yes/no for known country is derivable → VERIFY.
                continue
            return label
    return None


# ---------------------------------------------------------------------------
# Answer-mode classification (§6)
# ---------------------------------------------------------------------------

ASK_USER_PATTERNS: tuple[str, ...] = (
    r"\bexpected salary\b|\bsalary expectation\b|\bdesired salary\b|\bcompensation expectation\b|\btotal rewards\b",
    r"\binterview.*availab|\bavailab.*interview|\blist dates/times\b",
    r"\breference\b",
    # URLs/handles absent from CV must never be invented (§25).
    r"\bportfolio\b.*\burl\b|\bportfolio\b.*\blink\b|\bpersonal blog\b|\bportfolio.video\b|\bwebsite link\b",
    r"\bcodechef\b|\bcodeforces\b|\bhackerrank\b|\bstack overflow\b|\bleetcode\b.*\b(url|profile)\b",
    r"\btwitter\b|\bgithub\/gitlab\b|\bgithub,other\b|\bwebsite \(github|\bkaggle\b",
    r"\bhow did you hear\b|\bwhere did you.*hear\b|\bhow did you learn\b|\breferral source\b|\bapplication source\b",
    r"\binterviewed\b.*\bbefore\b|\bapplied\b.*\bbefore\b|\bpreviously employed\b|\bever been employed\b",
    r"\brelative\b.*\bcompan|\bfriend\b.*\bcompan|\bknow.*work at\b|\bpersonal connection\b|\bpersonal relationship\b|\bemployee'?s name\b",
    r"\bpronoun\b|\bpronounce your name\b",
    r"\bgaps in your employment\b",
    r"\btranscript\b",
    r"\bvisa\b.*\bstatus\b|\bcitizenship\b.*\bstatus\b|\bsecurity clearance\b|\bcriminal\b",
    r"\bconsent\b|\bprivacy notice\b|\bprivacy policy\b|\battest|\bcertify\b|\bdeclare\b",
    r"\bnon.?compet|\bagreement.*restrict\b",
    r"\bdisabilit|\brace or ethnicity\b|\bgender\b.*\bdiversity\b",
    r"\btext/sms\b|\bsms updates\b",
    r"\bown device\b|\bown computer\b",
    r"\bside job\b",
    r"\bsecurity certification products\b",
    r"\breason for leaving\b|\bwhy.*leaving\b",
    r"\binternship.*duration\b|\binternship.*type\b",
    r"\bpreferred field of interest\b|\bwhich areas.*interesting\b|\bwhich.*projects.*excited\b",
    r"\bextracurricular\b|\bhobbies\b|\bsports fan\b|\bdiscord\b.*\buse\b|\bmatch villains\b|\blevels.*played\b",
    r"\bai tools\b.*\busing\b|\bhow has ai changed\b",
    r"\bfavorite.*game\b|\btwitch\b",
    r"\bfrench\b.*\bproficient\b|\benglish\b.*\bskill\b|\blanguage skill\b",
    r"\bjapanese name\b",
    r"\bgrading system\b",
    r"\bcertifications? obtained\b|\bprofessional certifications\b",
    r"\blink to design\b|\bdesign\/implementation examples\b",
    r"\badditional attachments\b|\badditional countries\b|\bzip code of your primary\b|\bcity and state.*primary residence\b",
    r"\bwhat.*leetcode.*\b",
)

# AUTO_FILL allowlist (§6): only these map to fully-supported CV/user facts.
# Anything else falls through to VERIFY (never invent).
AUTO_FILL_PATTERNS: tuple[str, ...] = (
    r"\bfirst name\b|\blast name\b|\bfull name\b|\bwhat name do you go by\b",
    r"\bemail\b|\bphone\b|\bcountry code\b|\bcalling code\b|\bisd\b|\bdialing code\b",
    r"\blinkedin\b|\bgithub\b(?!.*gitlab)(?!.*,other)",
    r"\bdegree\b|\bqualification\b|\beducation\b|\buniversity\b|\bcollege\b(?!.*location.*e\.g)",
    r"\bcurrent (company|employer|role|job title|work arrangement|employment type)\b",
    r"\bwhen did you start your current role\b|\bcurrent role start\b",
    r"\bare you currently employed\b",
    r"\bwhere are you (currently |presently )?located\b|\bwhere are you based\b|\bcurrent location\b(?!.*e\.g)",
    r"\bpermanent.*address\b|\bfamily home\b|\bwhere were you born\b",
    r"\bcity\b.*\bcurrently located\b|\bstate\b.*\bcurrently located\b",
    r"\bcountry\b.*\blive in\b|\bnationality\b",
    r"\bpython\b.*\b(proficient|experience)\b|\btypescript\b.*\bproficient\b",
    r"\brag\b|\bmicroservices\b|\bpayment\b|\bcampus platform\b|\blms\b",
    r"\bneo4j\b|\bfastapi\b|\bdjango\b|\bdistributed systems\b|\bcuda\b|\bhpc\b",
    r"\bc\+\+\b.*\bstandard\b",
    r"\b600\+|\b31-day\b|\b2000\+\b",
    r"\bnotice period\b|\bserving.*notice\b|\bwilling to relocate\b|\bremote work\b",
    r"\bwork authorized\b|\bauthorized to work\b|\bsponsorship\b",
)

JOB_CONTEXT_PATTERNS: tuple[str, ...] = (
    r"\bwhy.*(?:this company|this role|this opportunity|this team|joining our team|work.*here|join us|hightouch|digital extremes)\b",
    r"\bwhy did you decide to apply\b",
    r"\bwhy are you interested\b",
    r"\bwhat motivates you\b|\bwhat are your career goals\b|\bwhere do you see yourself\b",
    r"\bwhat can you contribute\b|\bwhat would you contribute\b",
    r"\btell .*about yourself\b|\bintroduce yourself\b",
    r"\bcover letter\b|\bmotivation letter\b|\bpersonal statement\b|\bstatement of interest\b",
    r"\bdescribe.*(?:relevant experience|challenging project|relevant project|best personal|production project|bff layer|hardware devices|high-volume)\b",
    r"\bbiggest technical challenge\b",
    r"\bideal developer.*gitops\b",
    r"\bought to offer on your private cloud\b",
)

VERIFY_PATTERNS: tuple[str, ...] = (
    r"\byears?\b.*\bexperience\b|\bexperience\b.*\byears?\b|\bhow long\b",
    r"\bmeet.*qualification\b|\bdo you meet\b",
    r"\beligible\b|\bauthoriz\b|\bright to work\b",
    r"\bat least\b.*\byear|\bminimum\b.*\byear|\bor more\b",
    r"\bcommut|\brelocat|\bhybrid\b.*\bmode\b|\bonsite\b",
    r"\bavailable\b.*\bloc\b|\breside\b.*\bloc\b|\bbased in\b|\blocated in\b",
    r"\btotal rewards\b|\bpercentage.*coding\b|\bhands-on coding\b",
    r"\bfast-track\b.*\binterview\b",
    r"\b12\+ years\b|\b5\+ years\b|\b5 years of\b",
)

DO_NOT_ANSWER_PATTERNS: tuple[str, ...] = (
    r"^questions? that require a future answer$",
)


def classify_answer_mode(question: str, *, field_kind: str = "",
                         required: bool = True) -> tuple[AnswerMode, str]:
    """Classify a question into exactly one answer mode (§6).

    Order matters: DO_NOT_ANSWER > ASK_USER(sensitive/dynamic) >
    JOB_CONTEXT > VERIFY(explicit) > AUTO_FILL(allowlisted facts only) >
    VERIFY (default — never invent; contract §30 TRUTH > AUTOMATION).
    """
    q = (question or "").strip()
    ql = q.lower()

    for pat in DO_NOT_ANSWER_PATTERNS:
        if re.search(pat, ql):
            return AnswerMode.DO_NOT_ANSWER, f"do-not-answer placeholder: {pat}"

    sensitive = detect_sensitive(q)
    if sensitive:
        return AnswerMode.ASK_USER, f"sensitive/legal: {sensitive}"

    for pat in ASK_USER_PATTERNS:
        if re.search(pat, ql):
            return AnswerMode.ASK_USER, f"ask-user pattern: {pat}"

    for pat in JOB_CONTEXT_PATTERNS:
        if re.search(pat, ql):
            return AnswerMode.JOB_CONTEXT, f"job-context pattern: {pat}"

    for pat in VERIFY_PATTERNS:
        if re.search(pat, ql):
            return AnswerMode.VERIFY, f"verify pattern: {pat}"

    for pat in AUTO_FILL_PATTERNS:
        if re.search(pat, ql):
            return AnswerMode.AUTO_FILL, f"auto-fill allowlist: {pat}"

    # Supported/unsupported technology yes/no or years → AUTO_FILL with
    # explicit source (§8). Unknown technologies stay VERIFY.
    # "Have you worked on payment systems?" → Brom → AUTO_FILL.
    if re.search(r"\bpayment\b", ql) and re.search(r"\b(worked|experience|payment systems)\b", ql):
        return AnswerMode.AUTO_FILL, "auto-fill: Brom payment gateway evidence"
    if re.search(r"\bdo you (know|have)|have you (worked|used)|are you familiar|proficiency|familiarity\b|\byears?\b.*\bexperience\b", ql):
        tokens = re.findall(r"[a-z0-9+#.]+", ql)
        for tok in tokens:
            verdict = has_experience(tok)
            if verdict is False:
                if len(tok) >= 2 and tok not in ("do", "you", "have", "with", "and", "the", "for", "are"):
                    return AnswerMode.AUTO_FILL, f"tech support lookup: {tok} -> False (unsupported, §8)"
            elif verdict is True:
                if len(tok) >= 2 and tok not in ("do", "you", "have", "with", "and", "the", "for", "are"):
                    # Years-of-experience numbers still need VERIFY (§4: never
                    # manufacture precision); only boolean has_experience is AUTO_FILL.
                    if re.search(r"\byears?\b|\bhow many\b|\bhow long\b", ql):
                        continue
                    return AnswerMode.AUTO_FILL, f"tech support lookup: {tok} -> True"

    return AnswerMode.VERIFY, "default: no canonical fact → verify before submit"


# ---------------------------------------------------------------------------
# Location policy (§3)
# ---------------------------------------------------------------------------

CURRENT_LIVING_HINTS = (
    "currently live", "currently located", "currently based", "presently located",
    "where are you located", "where do you live", "where are you based",
    "current location", "present location", "base location", "based in",
    "current city", "present city", "city of residence",
)
PERMANENT_HINTS = (
    "permanent", "home address", "family home", "primary residence",
    "permanent address", "permanent city",
)
BIRTH_HINTS = ("born", "birthplace", "birth city", "place of birth")
COLLEGE_HINTS = ("college", "university location", "where is your college", "campus")


def resolve_location_context(question: str) -> str:
    """Return canonical location context for a question (§3)."""
    ql = question.lower()
    if any(h in ql for h in BIRTH_HINTS):
        return "birthplace"
    if any(h in ql for h in PERMANENT_HINTS):
        return "permanent_home"
    if any(h in ql for h in COLLEGE_HINTS):
        return "college"
    if any(h in ql for h in CURRENT_LIVING_HINTS):
        return "current_living"
    # Ambiguous "location" → default current_living but flag for review
    # when distinction matters (caller checks confidence).
    return "current_living"


LOCATION_FACTS: dict[str, dict[str, str]] = {
    "current_living": {
        "city": "Bhilai", "state": "Chhattisgarh", "country": "India",
        "full": "Bhilai, Chhattisgarh, India",
    },
    "college": {
        "city": "Bhilai", "state": "Chhattisgarh", "country": "India",
        "full": "Bhilai, Chhattisgarh, India",
    },
    "permanent_home": {
        "city": "Kurukshetra", "state": "Haryana", "country": "India",
        "full": "Kurukshetra, Haryana, India",
    },
    "birthplace": {
        "city": "Kurukshetra", "state": "Haryana", "country": "India",
        "full": "Kurukshetra, Haryana, India",
    },
}


def answer_location_question(question: str) -> tuple[str, str, float]:
    """Return (answer, context, confidence) for a location question."""
    ctx = resolve_location_context(question)
    facts = LOCATION_FACTS[ctx]
    ql = question.lower()
    if "pin" in ql or "zip" in ql or "postal" in ql:
        # PIN/ZIP is dynamic and not in CV → must not invent.
        return "", ctx, 0.0
    if "state" in ql and "city" not in ql:
        return facts["state"], ctx, 1.0
    if "country" in ql and "city" not in ql and "state" not in ql:
        return facts["country"], ctx, 1.0
    if "city" in ql and "state" not in ql and "country" not in ql:
        return facts["city"], ctx, 1.0
    return facts["full"], ctx, 1.0


# ---------------------------------------------------------------------------
# No-experience policy (§8)
# ---------------------------------------------------------------------------

SUPPORTED_TECHNOLOGIES: tuple[str, ...] = (
    "c++", "python", "javascript", "typescript", "sql",
    "next.js", "react.js", "react", "fastapi", "django",
    "postgresql", "mongodb", "redis", "neo4j", "docker", "linux",
    "rag", "multi-agent systems", "langchain", "ollama", "bm25", "cuda",
    "mern", "tailwind css", "framer motion", "gsap",
    "rest apis", "applied machine learning",
)

UNSUPPORTED_TECHNOLOGIES: tuple[str, ...] = (
    "aws", "terraform", "go", "golang", "rust", "scala", "spark",
    "swift", "spring boot", "kubernetes", "k8s",
)

_TECH_ALIASES: dict[str, str] = {
    "reactjs": "react", "react.js": "react",
    "k8s": "kubernetes", "golang": "go",
    "amazon web services": "aws",
    "retrieval augmented generation": "rag",
}


def normalize_tech(name: str) -> str:
    n = re.sub(r"[^a-z0-9+#.]+", " ", (name or "").lower()).strip()
    n = re.sub(r"\s+", " ", n)
    return _TECH_ALIASES.get(n, n)


def has_experience(technology: str) -> bool | None:
    """None = unknown (route to VERIFY); False = no experience (§8)."""
    n = normalize_tech(technology)
    supported = {normalize_tech(t) for t in SUPPORTED_TECHNOLOGIES}
    unsupported = {normalize_tech(t) for t in UNSUPPORTED_TECHNOLOGIES}
    if n in supported:
        return True
    if n in unsupported:
        return False
    return None


# ---------------------------------------------------------------------------
# Project-answer policy (§9)
# ---------------------------------------------------------------------------

PROJECT_RANKING: dict[str, list[str]] = {
    "rag": ["Causal AI — Multi-Agent RAG System"],
    "neo4j": ["Causal AI — Multi-Agent RAG System"],
    "bm25": ["Causal AI — Multi-Agent RAG System"],
    "langchain": ["Causal AI — Multi-Agent RAG System"],
    "ollama": ["Causal AI — Multi-Agent RAG System"],
    "multi-agent": ["Causal AI — Multi-Agent RAG System"],
    "fastapi": ["Ecera Systems — LMS/Job platform", "IIT Bhilai internship — campus platform"],
    "django": ["Brom — productivity + payments"],
    "payment": ["Brom — productivity + payments"],
    "microservices": ["IIT Bhilai internship — campus platform"],
    "react": ["IIT Bhilai internship — campus platform", "Freelance work"],
    "tailwind": ["IIT Bhilai internship — campus platform", "Freelance work"],
    "distributed": ["IIT Bhilai internship — campus platform", "Causal AI — Multi-Agent RAG System"],
}


def rank_projects_for_technology(technology: str) -> list[str]:
    n = normalize_tech(technology)
    for key, projects in PROJECT_RANKING.items():
        if key in n or n in key:
            return list(projects)
    return ["Ecera Systems — LMS/Job platform"]


# ---------------------------------------------------------------------------
# Contradiction detection (§18) — semantic, not string-based
# ---------------------------------------------------------------------------

# Fact keys that share a namespace and must not be collapsed.
LOCATION_NAMESPACES = (
    "current_living_city", "college_city", "permanent_home_city", "birth_city",
)
EMPLOYER_SINGLE_ACTIVE = "current_employer"


def detect_fact_contradiction(new_key: str, new_value: Any,
                              existing: dict[str, Any]) -> str | None:
    """Return a description if new fact contradicts active facts, else None.

    Context-aware: Bhilai (current) vs Kurukshetra (permanent) is VALID.
    Same-namespace conflicts (two current employers) are contradictions
    unless temporal bounds disambiguate (handled by caller via status).
    """
    nl = str(new_value or "").strip().lower()
    # Location namespaces never contradict each other.
    if new_key in LOCATION_NAMESPACES:
        for other_key in LOCATION_NAMESPACES:
            if other_key == new_key:
                continue
            _ = existing.get(other_key)
        return None
    # Generic city collapse guard.
    if new_key == "city" and existing:
        return ("generic 'city' fact would collapse contexts; use "
                "current_living_city / permanent_home_city / birth_city")
    # Single-active employer.
    if new_key in ("current_employer", "current_company",
                   "experience.current_company"):
        for k in ("current_employer", "current_company",
                  "experience.current_company"):
            if k in existing:
                old = str(existing[k] or "").strip().lower()
                if old and nl and old != nl:
                    return f"two active employers: {existing[k]!r} vs {new_value!r}"
    # Boolean/numeric contradiction.
    bool_pairs = (
        ("has_python_experience", "python_experience_years"),
    )
    for bkey, nkey in bool_pairs:
        if new_key == bkey and str(new_value).lower() in ("true", "yes"):
            if str(existing.get(nkey, "")).strip() == "0":
                return f"{bkey}=true contradicts {nkey}=0"
        if new_key == nkey and str(new_value).strip() == "0":
            if str(existing.get(bkey, "")).lower() in ("true", "yes"):
                return f"{nkey}=0 contradicts {bkey}=true"
    return None


# ---------------------------------------------------------------------------
# Pre-submission safety gate (§13)
# ---------------------------------------------------------------------------

@dataclass
class SafetyGateResult:
    ok: bool
    failures: list[str] = field(default_factory=list)

    def to_status(self) -> str:
        return "ready_to_submit" if self.ok else "needs_review"


_SENSITIVE_SUBMIT_BLOCK = (
    "race", "ethnicity", "religion", "veteran", "disability",
    "citizenship", "visa", "criminal", "clearance",
)


def safety_gate(*, question: str, answer: str | None,
                answer_mode: AnswerMode,
                confidence: float,
                has_source: bool,
                contradicts_higher_fact: bool = False,
                is_time_sensitive_static: bool = False,
                is_company_specific: bool = False,
                company_matches: bool = True,
                allowed_options: list[str] | None = None,
                numbers_supported: bool = True,
                dates_supported: bool = True) -> SafetyGateResult:
    """Deterministic validation pass before submitting (§13)."""
    failures: list[str] = []
    if not answer:
        failures.append("missing answer source")
    elif not has_source:
        failures.append("answer has no source")
    if answer_mode == AnswerMode.DO_NOT_ANSWER:
        failures.append("DO_NOT_ANSWER must never submit")
    if answer_mode == AnswerMode.ASK_USER:
        failures.append("ASK_USER requires user confirmation")
    if answer_mode in (AnswerMode.VERIFY, AnswerMode.JOB_CONTEXT):
        if confidence < AUTO_SUBMIT_DERIVED_THRESHOLD:
            failures.append(f"{answer_mode.value} confidence {confidence:.2f} below 0.90")
    elif answer_mode == AnswerMode.AUTO_FILL:
        if confidence < AUTO_SUBMIT_FACTUAL_THRESHOLD:
            failures.append(f"AUTO_FILL confidence {confidence:.2f} below 0.95")
    if contradicts_higher_fact:
        failures.append("contradicts higher-priority fact")
    if is_time_sensitive_static:
        failures.append("time-sensitive value treated as static")
    ql = question.lower()
    if any(s in ql for s in _SENSITIVE_SUBMIT_BLOCK):
        # Work-authorization yes/no for a known country is allowed via VERIFY;
        # anything else sensitive must not auto-submit.
        if "legally authorized" not in ql and "authorized to work" not in ql:
            failures.append("legal/sensitive value must not be guessed")
    if is_company_specific and not company_matches:
        failures.append("company-specific answer is not company-specific")
    if not numbers_supported:
        failures.append("numbers lack source")
    if not dates_supported:
        failures.append("dates lack source")
    if allowed_options:
        norm = {str(o).strip().lower() for o in allowed_options}
        if str(answer or "").strip().lower() not in norm:
            failures.append("answer does not match allowed options")
    return SafetyGateResult(ok=not failures, failures=failures)
