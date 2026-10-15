"""Canonical job-context extraction for the Wellfound DOM pipeline.

Single source of truth used by eligibility checks, answer generation, and
reporting. Replaces ad-hoc ``job["description"]`` strings (which previously
carried sidebar/boilerplate text) with a typed object carrying provenance,
completeness, and quality diagnostics.

Upstream-cause fix (not regex cleanup): contamination entered because
``extract_job_details`` fell back to ``main``/``body`` innerText and the
answer builder concatenated that raw text into the company-interest note.
This module separates the JD section from company-card chrome and refuses
to bless uncertain contexts for auto-submission.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Literal

# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

Confidence = Literal["high", "medium", "uncertain"]
Verdict = Literal["PASS", "REVIEW_REQUIRED", "REJECT"]


@dataclass
class JobContext:
    """Canonical, validated view of one job posting."""

    canonical_url: str = ""
    job_id: str = ""
    title: str = ""
    company: str = ""
    company_description: str = ""
    description: str = ""  # JD section only — never whole-page text
    requirements: str = ""
    experience_requirements: str = ""
    work_arrangement: str = ""
    location: str = ""
    sponsorship: str = ""
    employment_type: str = ""
    compensation: str = ""
    source_url: str = ""
    extraction_scope: str = ""  # e.g. jd-section:About the job
    confidence: Confidence = "uncertain"
    completeness: str = "missing"  # complete | partial | missing
    warnings: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    raw_excerpt: str = ""  # bounded original excerpt for debugging

    def to_job_dict(self) -> dict[str, Any]:
        """Backward-compatible dict for guardrails/answer_generator."""
        return {
            "title": self.title,
            "company": self.company,
            "description": self.description,
            "location": self.location or self.work_arrangement,
            "employment_type": self.employment_type,
            "canonical_url": self.canonical_url,
            "external_job_id": self.job_id,
            "_context": self,
        }


# ---------------------------------------------------------------------------
# Boilerplate / contamination signals (deterministic, no company hardcodes)
# ---------------------------------------------------------------------------

#: Startup-card / hiring-chrome fragments that are NEVER job description.
CARD_FRAGMENT_RES = (
    re.compile(r"discover\s*startups?", re.IGNORECASE),
    re.compile(r"actively\s+hiring", re.IGNORECASE),
    re.compile(r"top\s+\d+\s*%\s+of\s+responders?", re.IGNORECASE),
    re.compile(r"responds?\s+within", re.IGNORECASE),
    re.compile(r"view\s+\d+\s+jobs?", re.IGNORECASE),
    re.compile(r"share\s*[⋮:]\s*follow", re.IGNORECASE),
)

#: Section headings that terminate the JD (company chrome / recommendations).
#:
#: NOTE: "interview process" is deliberately NOT a stop heading. Evidence
#: (Swept Gaming 4821611-web-developer-full-stack-java): the live JD contains
#: "... Equity terms will be discussed during the interview process based on
#: experience ..." as ordinary prose inside the COMPENSATION & LOCATION
#: paragraph. Treating that bare substring as a section boundary false-fired
#: ``recommendation_text_in_jd`` and rejected a legitimate JD. Genuine page
#: chrome is covered by the remaining patterns below.
STOP_HEADING_RES = (
    re.compile(r"about the company", re.IGNORECASE),
    re.compile(r"similar jobs", re.IGNORECASE),
    re.compile(r"jobs?\s+at\s+", re.IGNORECASE),
    re.compile(r"more jobs", re.IGNORECASE),
    re.compile(r"other jobs", re.IGNORECASE),
    re.compile(r"recommended (jobs|for you)", re.IGNORECASE),
)

#: JD section headings (start of the real description).
JD_HEADING_RES = (
    re.compile(r"about the (job|role)", re.IGNORECASE),
    re.compile(r"what you will work on", re.IGNORECASE),
    re.compile(r"what you('|’)?(ll| will) do", re.IGNORECASE),
    re.compile(r"^job description", re.IGNORECASE),
    re.compile(r"^responsibilities", re.IGNORECASE),
    re.compile(r"^requirements", re.IGNORECASE),
    re.compile(r"who you are", re.IGNORECASE),
    re.compile(r"what we('|’)?re looking for", re.IGNORECASE),
)

_UI_WORDS = (
    "apply",
    "save",
    "share",
    "follow",
    "search",
    "filter",
    "login",
    "sign in",
    "jobs",
    "companies",
    "salaries",
)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _truncate(text: str, limit: int = 20000) -> str:
    text = text or ""
    return text if len(text) <= limit else text[:limit]


def split_jd_and_company(sections: list[dict[str, str]]) -> tuple[str, str]:
    """Split ordered ``{heading, body}`` sections into (jd, company_info).

    Sections at/after a STOP heading are company chrome / recommendations
    and never join the JD. Pure-structure split — no keyword fabrication.
    """
    jd_parts: list[str] = []
    company_parts: list[str] = []
    stopped = False
    for sec in sections:
        heading = _clean(sec.get("heading", ""))
        body = _clean(sec.get("body", ""))
        if not body:
            continue
        if any(rx.search(heading) for rx in STOP_HEADING_RES):
            stopped = True
        if stopped:
            company_parts.append(body)
            continue
        if any(rx.search(heading) for rx in JD_HEADING_RES) or not jd_parts:
            # First non-stop section defaults to JD when headings are
            # missing (conservative: still validated by quality checks).
            jd_parts.append(body)
        else:
            company_parts.append(body)
    return _clean(" ".join(jd_parts)), _clean(" ".join(company_parts))


def build_job_context(
    *,
    canonical_url: str = "",
    job_id: str = "",
    title: str = "",
    company: str = "",
    jd_text: str = "",
    company_text: str = "",
    location: str = "",
    employment_type: str = "",
    compensation: str = "",
    extraction_scope: str = "",
) -> JobContext:
    """Assemble a canonical context with provenance and completeness."""
    jd = _clean(jd_text)
    ctx = JobContext(
        canonical_url=canonical_url,
        job_id=job_id,
        title=_clean(title),
        company=_clean(company),
        company_description=_clean(company_text)[:4000],
        description=_truncate(jd),
        location=_clean(location),
        employment_type=_clean(employment_type),
        compensation=_clean(compensation),
        source_url=canonical_url,
        extraction_scope=extraction_scope or "unknown",
        raw_excerpt=_truncate(jd, 2000),
    )
    if len(jd) >= 2000:
        ctx.completeness = "complete"
    elif len(jd) >= 50:
        ctx.completeness = "partial"
    else:
        ctx.completeness = "missing"
    # Confidence comes from the quality gate below; default uncertain.
    verdict, diagnostics = check_context_quality(ctx)
    if verdict == "PASS" and ctx.completeness == "complete":
        ctx.confidence = "high"
    elif verdict == "PASS":
        ctx.confidence = "medium"
    else:
        ctx.confidence = "uncertain"
    for diag in diagnostics:
        if diag["severity"] in ("error", "warning"):
            ctx.warnings.append(f"{diag['code']}:{diag['detail'][:160]}")
    for fname in ("title", "company", "description"):
        if not getattr(ctx, fname):
            ctx.missing_fields.append(fname)
    return ctx


# ---------------------------------------------------------------------------
# Deterministic context-quality checks (diagnostics, never silent rewrite)
# ---------------------------------------------------------------------------


def check_context_quality(ctx: JobContext) -> tuple[Verdict, list[dict[str, str]]]:
    """Validate a canonical context. Returns (verdict, diagnostics).

    - REJECT: card fragments, nav/recommendation text, duplicated blocks.
    - REVIEW_REQUIRED: truncation, UI-heavy text, title/company mismatch.
    - PASS: clean.
    """
    diagnostics: list[dict[str, str]] = []
    jd = ctx.description or ""
    low = jd.lower()

    def add(severity: str, code: str, detail: str) -> None:
        diagnostics.append({"severity": severity, "code": code, "detail": detail})

    # 1. Startup-card fragments.
    for rx in CARD_FRAGMENT_RES:
        m = rx.search(jd)
        if m:
            start = max(0, m.start() - 60)
            add(
                "error",
                "startup_card_fragment",
                f"matched {m.group(0)!r} in context: ...{jd[start : m.end() + 60]!r}...",
            )
            break
    # 2. Recommendation / nav text inside the JD.
    for rx in STOP_HEADING_RES:
        m = rx.search(jd)
        if m and len(jd) > 200:
            # A stop heading buried mid-JD means sections were concatenated.
            add(
                "error",
                "recommendation_text_in_jd",
                f"section boundary {m.group(0)!r} found inside JD body",
            )
            break
    # 3. Repeated / concatenated company names.
    if ctx.company:
        name = re.escape(ctx.company.strip())
        reps = len(re.findall(name, jd, re.IGNORECASE))
        glued = re.search(
            rf"(?:discover\s*startups?)?\s*{name}\s*{name}", jd, re.IGNORECASE
        )
        if reps >= 4 or glued:
            add(
                "error",
                "repeated_company_name",
                f"company name appears {reps}x (glued={bool(glued)})",
            )
    # 4. Multiple unrelated company names (heuristic: capitalized tokens
    #    with hiring chrome nearby). Conservative: flag only when card
    #    fragments co-occur with 3+ distinct Title-Case bigrams.
    if any(rx.search(jd) for rx in CARD_FRAGMENT_RES):
        bigrams = set(re.findall(r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){1,2})\b", jd))
        if len(bigrams) >= 4:
            add(
                "error",
                "multiple_company_names",
                f"{len(bigrams)} distinct capitalized names with card chrome",
            )
    # 5. Duplicated text blocks (same 40+ char sentence 3+ times).
    sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+", jd) if len(s.strip()) > 40
    ]
    seen: dict[str, int] = {}
    for s in sentences:
        seen[s] = seen.get(s, 0) + 1
    if any(c >= 3 for c in seen.values()):
        add("error", "duplicated_blocks", "a 40+ char block repeats 3+ times")
    # 6. Truncated sentences from extraction boundaries.
    if jd and not re.search(r"[.!?:;)\]]\s*$", jd):
        tail = jd[-80:]
        if len(jd) > 100 and re.search(r"\b\w{2,}$", tail):
            add("warning", "truncated_sentence", f"JD ends mid-sentence: ...{tail!r}")
    # 7. UI-text ratio.
    words = re.findall(r"[A-Za-z]+", low)
    if len(words) >= 40:
        ui_hits = sum(1 for w in _UI_WORDS if w in low)
        ratio = ui_hits / max(1, len(words) / 50)
        if ratio > 1.2:
            add(
                "warning",
                "ui_text_ratio_high",
                f"ui_terms={ui_hits} words={len(words)}",
            )
    # 8. Title/company mismatch with extracted content.
    if ctx.title:
        tokens = {
            t for t in re.findall(r"[a-z0-9+#.]+", ctx.title.lower()) if len(t) > 3
        }
        if tokens:
            present = sum(1 for t in tokens if t in low)
            if present / len(tokens) < 0.3 and len(jd) > 200:
                add(
                    "warning",
                    "title_content_mismatch",
                    f"only {present}/{len(tokens)} title tokens in JD",
                )
    if not jd or len(jd) < 50:
        add("error", "jd_missing_or_thin", f"jd_len={len(jd)}")

    if any(d["severity"] == "error" for d in diagnostics):
        return "REJECT", diagnostics
    if diagnostics:
        return "REVIEW_REQUIRED", diagnostics
    return "PASS", diagnostics
