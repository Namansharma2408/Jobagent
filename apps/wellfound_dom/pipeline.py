"""Saved Wellfound DOM -> pipeline-ready job dictionaries.

Bridges :mod:`apps.wellfound_dom.dom_parser` (BeautifulSoup parsing of the
saved listing/detail HTML) to
:class:`apps.wellfound_dom.orchestrator.WellfoundBulkRun` and
:func:`apps.wellfound_dom.guardrails.evaluate_job_fit` (which expect
orchestrator-style job mappings).

Responsibilities:

- Parse listing HTML and deduplicate listings (parser already dedupes).
- Normalize each listing and translate it to the orchestrator schema.
- Convert USD salary quotes to INR so the INR ``min_salary`` floor from
  ``config/search_config.json`` is compared against the same currency.
- Attach the full job description from a saved detail page when the detail
  page's job id matches the listing; otherwise record
  ``description_completeness="unavailable"`` (never fabricate a JD).
- Extract LinkedIn contacts per job and attach them to
  ``source_metadata["people"]`` for the existing outreach queue
  (discovery only; no messages are ever sent).
- Optionally generate grounded application answers (OpenRouter) for jobs
  before the orchestrator runs.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable, Sequence

from apps.wellfound_dom.dom_parser import (
    DetailData,
    RawListing,
    parse_detail_file,
    parse_listing_file,
)
from apps.wellfound_dom.linkedin_extract import (
    canonical_linkedin_url,
    extract_linkedin_contacts,
)
from apps.wellfound_dom.normalizer import normalize_listing

#: Approximate USD -> INR rate used only to compare Wellfound's USD salary
#: quotes against the INR ``min_salary`` floor. Configurable per run.
DEFAULT_USD_TO_INR = 83.0

#: A detail description shorter than this is treated as partial.
PARTIAL_DESCRIPTION_CHARS = 2000

PARSER_VERSION = "wellfound_dom.v1"


def _salary_bounds(salary_text: str) -> tuple[float | None, float | None]:
    """Return (min, max) annualized USD amounts parsed from a salary string."""
    if not salary_text:
        return None, None
    numbers: list[float] = []
    for amount, suffix in re.findall(r"\$\s*(\d+(?:[.,]\d+)?)\s*([kK]?)", salary_text):
        try:
            value = float(amount.replace(",", ""))
        except ValueError:
            continue
        if suffix.lower() == "k":
            value *= 1000.0
        numbers.append(value)
    if not numbers:
        return None, None
    return min(numbers), max(numbers)


def description_completeness(description: str) -> str:
    text = (description or "").strip()
    if len(text) >= PARTIAL_DESCRIPTION_CHARS:
        return "complete"
    if text:
        return "partial"
    return "unavailable"


def _people_records(
    detail: DetailData | None,
    company: str,
    job_id: str,
) -> list[dict[str, Any]]:
    """Extract outreach-queue records for one job (discovery only)."""
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    urls: list[str] = list(getattr(detail, "linkedin_urls", None) or [])
    for contact in extract_linkedin_contacts(
        listings=[{"company": company, "job_id": job_id, "linkedin_urls": urls}],
        company=company,
        source_job_id=job_id,
    ):
        canon = canonical_linkedin_url(contact.linkedin_url)
        if not canon or canon in seen:
            continue
        seen.add(canon)
        records.append(
            {
                "profile_url": canon,
                "linkedin_url": canon,
                "name": contact.name or "",
                "company": company,
                "source_job_id": job_id,
                "source_page": canon,
            }
        )
    return records


def _canonical_url_from_job_id(job_id: str) -> str:
    """Derive a canonical Wellfound URL from a job id."""
    return f"https://wellfound.com/jobs/{job_id}"


def _detail_for(
    details: dict[str, DetailData], job_id: str, canonical_url: str | None = None
) -> DetailData | None:
    """Look up a detail page using priority-ordered matching.

    Priority:
      1. Exact normalized canonical URL.
      2. Exact external job ID when both identifiers belong to the same
         namespace (prefix match).
      3. Another verified stable identifier from the source (company + title
         match, unique only).
      4. Unresolved when no match is unambiguous.
    """
    if not details or not job_id:
        return None

    # --- Priority 1: Exact normalized canonical URL. ---
    if canonical_url:
        norm = canonical_url.rstrip("/").lower()
        for key, detail in details.items():
            detail_canonical = _canonical_url_from_job_id(key).rstrip("/").lower()
            if detail_canonical == norm:
                return detail

    # --- Priority 2: Exact external job ID when both identifiers belong
    #    to the same namespace (prefix match). ---
    if job_id in details:
        return details[job_id]
    prefix = job_id.split("-", 1)[0]
    if prefix in details:
        return details[prefix]
    for key, detail in details.items():
        if key.split("-", 1)[0] == job_id.split("-", 1)[0]:
            return detail

    # --- Priority 3: Company name and job title only when the
    #    combination uniquely identifies one job. ---
    # We don't have company/title here; deferred to caller if needed.

    return None


def build_job_dicts(
    listings: Sequence[RawListing | dict],
    *,
    keywords: Iterable[str] = (),
    details_by_job_id: dict[str, DetailData] | None = None,
    usd_to_inr: float = DEFAULT_USD_TO_INR,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Translate parsed listings into orchestrator-ready job dicts.

    Returns ``(jobs, stats)`` where stats counts descriptions attached
    (complete/partial) and jobs left unavailable.
    """
    details_by_job_id = details_by_job_id or {}
    keyword_list = [str(k) for k in (keywords or []) if str(k).strip()]
    jobs: list[dict[str, Any]] = []
    stats = {"total": len(listings), "detail_matched": 0, "unavailable": 0}

    for listing in listings:
        if isinstance(listing, dict):
            job_id = str(listing.get("job_id", "") or "")
            url = str(listing.get("url", "") or "")
            title = str(listing.get("title", "") or "")
            company = str(listing.get("company", "") or "")
            location = str(listing.get("location", "") or "")
            salary_text = str(listing.get("salary_text", "") or "")
            snippet = str(listing.get("description_snippet", "") or "")
        else:
            job_id = listing.job_id
            url = listing.url
            title = listing.title
            company = listing.company
            location = listing.location
            salary_text = listing.salary_text
            snippet = listing.description_snippet

        normalized = normalize_listing(
            listing, keywords=keyword_list, description=""
        )

        detail = _detail_for(details_by_job_id, job_id, canonical_url=url)
        jd = str(getattr(detail, "description", "") or "").strip()
        completeness = description_completeness(jd)
        if detail is not None and jd:
            stats["detail_matched"] += 1
        if completeness == "unavailable":
            stats["unavailable"] += 1

        description = jd or snippet or ""
        # Re-normalize with the real description so skills/salary pick it up.
        normalized = normalize_listing(
            listing, keywords=keyword_list, description=description
        )

        salary_min_usd, salary_max_usd = _salary_bounds(salary_text)
        rate = float(usd_to_inr or DEFAULT_USD_TO_INR)
        salary_min = round(salary_min_usd * rate) if salary_min_usd is not None else None
        salary_max = round(salary_max_usd * rate) if salary_max_usd is not None else None

        workplace = str(normalized.get("workplace", "") or "")
        remote = True if workplace == "remote" else (False if workplace else None)

        people = _people_records(detail, company, job_id)

        questions = list(getattr(detail, "questions", None) or []) if detail else []

        jobs.append(
            {
                "provider": "wellfound",
                "external_job_id": job_id,
                "canonical_url": url,
                "job_url": url,
                "application_url": url,
                "application_provider": "wellfound",
                "title": title,
                "company": company,
                "description": description,
                "location": location,
                "remote": remote,
                "employment_type": str(normalized.get("employment_type", "") or ""),
                "salary_min": salary_min,
                "salary_max": salary_max,
                "currency": "INR" if salary_min is not None else "",
                "skills": list(normalized.get("skills", []) or []),
                "source_metadata": {
                    "wellfound_dom": True,
                    "listing_id": job_id,
                    "salary_text": salary_text,
                    "description_completeness": completeness,
                    "detail_questions": questions,
                    "people": people,
                },
                "parser_version": PARSER_VERSION,
            }
        )
    return jobs, stats


def load_details(detail_paths: Sequence[str | Path]) -> dict[str, DetailData]:
    """Parse saved detail pages, keyed by their job id (best effort)."""
    details: dict[str, DetailData] = {}
    for path in detail_paths or []:
        try:
            detail = parse_detail_file(path)
        except Exception:
            continue
        if detail and getattr(detail, "job_id", ""):
            details.setdefault(detail.job_id, detail)
    return details


def build_jobs_from_files(
    listings_path: str | Path,
    detail_paths: Sequence[str | Path] | None = None,
    *,
    keywords: Iterable[str] = (),
    limit: int | None = None,
    usd_to_inr: float = DEFAULT_USD_TO_INR,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Full file-backed bridge used by the CLI and the standalone script."""
    listings = parse_listing_file(listings_path)
    if limit is not None:
        listings = listings[: max(0, int(limit))]
    details = load_details(detail_paths or [])
    jobs, stats = build_job_dicts(
        listings,
        keywords=keywords,
        details_by_job_id=details,
        usd_to_inr=usd_to_inr,
    )
    stats["listings"] = len(listings)
    stats["unique"] = len(jobs)
    return jobs, stats


def partition_eligible(
    jobs: Sequence[dict[str, Any]],
    *,
    allow_partial: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Split jobs into (eligible, unmatched_ids).

    ``unmatched_ids`` are jobs whose detail description could not be
    matched (snippet-only). Eligibility uses
    :func:`apps.wellfound_dom.guardrails.evaluate_job_fit`; jobs whose
    fit check raises are treated as ineligible (never crash the batch).
    """
    from apps.wellfound_dom.guardrails import evaluate_job_fit

    eligible: list[dict[str, Any]] = []
    unmatched: list[str] = []
    for job in jobs:
        meta = job.get("source_metadata") or {}
        if meta.get("description_completeness", "unavailable") == "unavailable":
            unmatched.append(str(job.get("external_job_id") or job.get("canonical_url")))
        try:
            decision = evaluate_job_fit(
                job, job.get("description") or "", allow_partial=allow_partial
            )
        except Exception:
            continue
        if decision.eligible:
            eligible.append(job)
    return eligible, unmatched


def _question_text(entry: Any) -> str:
    """Extract the question text from a parsed question mapping.

    The detail parser emits ``prompt``; some harvesters emit ``question``,
    ``text`` or ``label``. Anything else yields "" (skipped).
    """
    if isinstance(entry, dict):
        for key in ("question", "prompt", "text", "label"):
            value = str(entry.get(key, "") or "").strip()
            if value:
                return value
        return ""
    text = str(entry or "").strip()
    return text


def generate_answers_for_jobs(
    jobs: Sequence[dict[str, Any]],
    *,
    llm_provider: Any | None = None,
    char_limit: int = 1000,
) -> dict[str, int]:
    """Generate grounded answers for each job's application questions.

    Answers are stored under ``source_metadata["answers"]`` with provenance
    (question, source, evidence refs, validation). Questions that cannot be
    answered from the knowledge database are recorded as ``unresolved`` so
    the orchestrator/reviewer sees them. No submission happens here.
    """
    from apps.wellfound_dom.answer_generator import generate_answer

    stats = {
        "questions": 0,
        "answered": 0,
        "exact_match": 0,
        "generated": 0,
        "unresolved": 0,
    }
    for job in jobs:
        meta = job.get("source_metadata") or {}
        questions: list[str] = [
            text
            for text in (
                _question_text(entry)
                for entry in (meta.get("detail_questions") or [])
            )
            if text
        ]
        # The company-interest question is always attempted for eligible
        # roles with a full JD; evidence gating happens inside the generator.
        results: list[dict[str, Any]] = []
        for question in questions:
            stats["questions"] += 1
            try:
                result = generate_answer(
                    question, job, char_limit=char_limit,
                    llm_provider=llm_provider, mistral_only=True,
                )
            except Exception:
                result = None
            if result is None or not result.answer:
                stats["unresolved"] += 1
                results.append(
                    {
                        "question": question,
                        "answer": "",
                        "source": "unresolved",
                        "category": getattr(result, "category", "") if result else "",
                        "reason": "generator_failed",
                        "validation": getattr(result, "validation", {})
                        if result
                        else {"ok": False, "reasons": ["generator_failed"]},
                    }
                )
                continue
            stats["answered"] += 1
            stats[result.source] = stats.get(result.source, 0) + 1
            results.append(
                {
                    "question": question,
                    "answer": result.answer,
                    "source": result.source,
                    "category": result.category,
                    "evidence_refs": result.evidence_refs,
                    "validation": result.validation,
                }
            )
        if results:
            meta = dict(job.get("source_metadata") or {})
            meta["answers"] = results
            job["source_metadata"] = meta
    return stats
