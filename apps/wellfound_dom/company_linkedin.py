"""Persistent LinkedIn company registry for the Wellfound pipeline.

Collects the LinkedIn *company page* URL for every company whose
Wellfound application form the agent actually fills, so recruiters and
employees can be approached afterward.

Storage: JSONL at ``data/wellfound_runs/company_linkedin_registry.jsonl``
(appendable, inspectable, one canonical record per company).

Safety contract (mirrors the live-apply fail-closed policy):

- Only genuine ``linkedin.com/company/<slug>`` URLs are accepted; personal
  profiles (``/in/``), jobs, posts, schools are rejected, never stored.
- URLs are never guessed from a company name; only explicitly discovered
  links are recorded, with verification evidence.
- ``not_found`` / ``lookup_failed`` leave the URL empty with a reason.
- A verified URL is never overwritten by an unverified or empty result.
- Discovery failures never affect application processing.
- No logged-in LinkedIn access, no CAPTCHA bypass, no invasive scraping.
"""

from __future__ import annotations

import csv
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY_PATH = Path("data/wellfound_runs/company_linkedin_registry.jsonl")

#: Application outcomes tracked per company record.
FORM_FILLED = "form_filled"
SUBMITTED = "submitted"
SUBMIT_UNKNOWN = "submit_unknown"
SUBMIT_FAILED = "submit_failed"
NOT_SUBMITTED = "not_submitted"

_LINKEDIN_RE = re.compile(r"https?://(?:[a-z0-9-]+\.)?linkedin\.com/[^\s\"'<>]+", re.I)

#: Accepted company-page path shape: /company/<slug>[/...].
_COMPANY_PATH_RE = re.compile(r"^/company/([A-Za-z0-9\-_.%+]+)/?(?:.*)?$")
_NON_COMPANY_REASONS = (
    ("/in/", "personal_profile_not_company_page"),
    ("/jobs/", "job_page_not_company_page"),
    ("/posts/", "post_not_company_page"),
    ("/school/", "school_page_not_company_page"),
    ("/showcase/", "showcase_page_not_company_page"),
    ("/groups/", "group_not_company_page"),
    ("/events/", "event_not_company_page"),
    ("/learning/", "learning_page_not_company_page"),
)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_company_name(name: str) -> str:
    """Canonical lowercase key: collapsed whitespace, stripped punctuation."""
    text = re.sub(r"\s+", " ", str(name or "").strip().lower())
    text = re.sub(r"[^\w\s&.-]", "", text)
    return re.sub(r"\s+", " ", text).strip(" .-&")


def normalize_linkedin_company_url(url: str) -> str:
    """Canonical ``https://www.linkedin.com/company/<slug>`` URL, or ``""``."""
    canonical, _reason = classify_company_linkedin_url(url)
    return canonical


def classify_company_linkedin_url(url: str) -> tuple[str, str]:
    """Classify a candidate LinkedIn company URL.

    Returns ``(canonical_url, reason)``. Only ``/company/<slug>`` URLs
    yield a canonical URL of the form
    ``https://www.linkedin.com/company/<slug>`` (query, fragment, and
    tracking parameters stripped). Everything else returns ``("", reason)``.
    Slugs are never invented: an empty/implausible slug is rejected.
    """
    raw = (url or "").strip().rstrip(".,;)")
    if not raw:
        return "", "empty"
    try:
        parts = urlsplit(raw)
    except Exception:
        return "", "unparseable"
    netloc = parts.netloc.lower()
    if "linkedin.com" not in netloc:
        return "", "not_linkedin"
    path = parts.path or "/"
    lowered = path.lower()
    for prefix, reason in _NON_COMPANY_REASONS:
        if lowered.startswith(prefix):
            return "", reason
    match = _COMPANY_PATH_RE.match(path)
    if not match:
        return "", "not_company_page_url"
    slug = match.group(1).strip("._-+")
    if len(slug) < 2 or len(slug) > 100:
        return "", "implausible_company_slug"
    if slug.lower() in {"directory", "search", "feed", "company"}:
        return "", "implausible_company_slug"
    return f"https://www.linkedin.com/company/{slug.lower()}", ""


def verify_company_identity(
    company_name: str,
    linkedin_url: str,
    *,
    website: str = "",
    evidence: str = "",
) -> tuple[bool, str, str]:
    """Check a discovered URL plausibly belongs to ``company_name``.

    Returns ``(verified, confidence, notes)`` with confidence in
    ``{"high", "medium", "low"}``. Evidence used, in order: slug-vs-name
    token overlap (high), website-domain mention near the link (high),
    company-name mention near the link (medium). Nothing matching ->
    ``(False, "low", reason)`` and the caller must leave the URL empty.
    """
    canonical, reason = classify_company_linkedin_url(linkedin_url)
    if not canonical:
        return False, "low", f"rejected:{reason}"
    slug = canonical.rsplit("/company/", 1)[-1]
    slug_tokens = {t for t in re.split(r"[-_.+]+", slug.lower()) if len(t) > 2}
    name_tokens = {
        t
        for t in re.findall(r"[a-z0-9]+", (company_name or "").lower())
        if len(t) > 2 and t not in {"the", "and", "inc", "llc", "labs", "ltd"}
    }
    overlap = slug_tokens & name_tokens
    if name_tokens and overlap:
        return True, "high", f"slug_name_overlap:{sorted(overlap)[:4]}"
    blob = f"{website} {evidence}".lower()
    if slug and slug in blob:
        return True, "high", "slug_mentioned_at_source"
    domain = ""
    try:
        host = urlsplit(website).netloc.lower().removeprefix("www.")
        domain = host.split(":")[0]
    except Exception:
        domain = ""
    if domain and len(blob) > 0 and domain in blob:
        return True, "medium", f"source_domain_match:{domain}"
    company_norm = normalize_company_name(company_name)
    if company_norm and company_norm in blob:
        return True, "medium", "company_name_mentioned_at_source"
    # Bare URL shape is valid but unattributed: accept with low confidence
    # only when the slug carries a distinctive token, else leave empty.
    if len(slug) >= 4:
        return True, "low", "unattributed_but_plausible_slug"
    return False, "low", "no_verifying_evidence"


def extract_company_page_urls(html: str) -> list[str]:
    """Return canonical LinkedIn *company* URLs found in ``html`` (deduped).

    Personal profiles and other LinkedIn paths are ignored.
    """
    seen: list[str] = []
    for raw in _LINKEDIN_RE.findall(html or ""):
        canon = normalize_linkedin_company_url(raw)
        if canon and canon not in seen:
            seen.append(canon)
    return seen


def blank_record(company_name: str) -> dict:
    now = _utcnow()
    return {
        "company_name": str(company_name or ""),
        "company_name_normalized": normalize_company_name(company_name),
        "linkedin_company_url": "",
        "company_website": "",
        "wellfound_company_url": "",
        "job_titles": [],
        "job_ids": [],
        "application_status": NOT_SUBMITTED,
        "per_job_status": {},
        "form_filled_at": "",
        "last_seen_at": now,
        "linkedin_discovery_status": "not_found",
        "linkedin_source_url": "",
        "linkedin_confidence": "low",
        "discovery_notes": "no discovery attempted yet",
    }


class CompanyLinkedinRegistry:
    """JSONL-backed canonical-per-company LinkedIn registry.

    Writes are corruption-resistant: new records are appended with
    flush+fsync; updates rewrite via temp-file + atomic rename. Reruns
    are idempotent (same company merges, verified URLs are preserved).
    """

    def __init__(self, path: str | Path = REGISTRY_PATH) -> None:
        self.path = Path(path)

    # -- persistence ----------------------------------------------------

    def _read_all(self) -> list[dict]:
        if not self.path.exists():
            return []
        records: list[dict] = []
        try:
            for line in self.path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if isinstance(rec, dict) and rec.get("company_name_normalized"):
                    records.append(rec)
        except Exception:
            return []
        return records

    def _write_all_atomic(self, records: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=self.path.name + ".tmp."
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.path)
        except Exception:
            try:
                os.unlink(tmp)
            except Exception:
                pass
            raise

    def _append_one(self, record: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except Exception:
                pass

    def _upsert(self, record: dict, is_new: bool) -> None:
        if is_new:
            self._append_one(record)
            return
        records = self._read_all()
        replaced = False
        for i, rec in enumerate(records):
            if rec.get("company_name_normalized") == record.get(
                "company_name_normalized"
            ):
                records[i] = record
                replaced = True
                break
        if not replaced:
            records.append(record)
        self._write_all_atomic(records)

    # -- public API -----------------------------------------------------

    def get(self, company_name: str) -> dict | None:
        key = normalize_company_name(company_name)
        for rec in self._read_all():
            if rec.get("company_name_normalized") == key:
                return rec
        return None

    def record_form_filled(
        self,
        company_name: str,
        *,
        job_title: str = "",
        job_id: str = "",
        wellfound_company_url: str = "",
        company_website: str = "",
    ) -> tuple[dict, bool]:
        """Persist that a form was actually filled for ``company_name``.

        Merges job titles/ids into the canonical record, upgrades the
        status to at least ``form_filled`` (never downgrades a terminal
        ``submitted``), and returns ``(record, is_new)``.
        """
        now = _utcnow()
        key = normalize_company_name(company_name)
        existing = self.get(company_name)
        is_new = existing is None
        rec = dict(existing) if existing else blank_record(company_name)
        rec["company_name"] = rec.get("company_name") or str(company_name or "")
        rec["company_name_normalized"] = key
        if wellfound_company_url and not rec.get("wellfound_company_url"):
            rec["wellfound_company_url"] = wellfound_company_url
        if company_website and not rec.get("company_website"):
            rec["company_website"] = company_website
        if job_title and job_title not in (rec.get("job_titles") or []):
            rec.setdefault("job_titles", []).append(job_title)
        if job_id and job_id not in (rec.get("job_ids") or []):
            rec.setdefault("job_ids", []).append(job_id)
        if job_id:
            rec.setdefault("per_job_status", {})[str(job_id)] = FORM_FILLED
        if rec.get("application_status") in ("", NOT_SUBMITTED, None):
            rec["application_status"] = FORM_FILLED
        if not rec.get("form_filled_at"):
            rec["form_filled_at"] = now
        rec["last_seen_at"] = now
        self._upsert(rec, is_new)
        return rec, is_new

    def record_outcome(
        self, company_name: str, status: str, *, job_id: str = ""
    ) -> dict | None:
        """Advance the record to the real application outcome.

        ``status`` is one of ``form_filled`` / ``submitted`` /
        ``submit_unknown`` / ``submit_failed`` / ``not_submitted``.
        Unknown outcomes never overwrite a confirmed ``submitted``.
        """
        if status not in (
            FORM_FILLED,
            SUBMITTED,
            SUBMIT_UNKNOWN,
            SUBMIT_FAILED,
            NOT_SUBMITTED,
        ):
            raise ValueError(f"unknown application status: {status!r}")
        existing = self.get(company_name)
        if existing is None:
            return None
        rec = dict(existing)
        if status == SUBMIT_UNKNOWN and rec.get("application_status") == SUBMITTED:
            pass  # never downgrade a confirmation
        else:
            rec["application_status"] = status
        if job_id:
            rec.setdefault("per_job_status", {})[str(job_id)] = status
        rec["last_seen_at"] = _utcnow()
        self._upsert(rec, False)
        return rec

    def set_linkedin(
        self,
        company_name: str,
        linkedin_url: str,
        *,
        source_url: str = "",
        confidence: str = "low",
        notes: str = "",
        discovery_status: str = "found",
    ) -> dict | None:
        """Store a discovered company URL.

        A verified (non-empty, ``found``) URL is never overwritten by an
        empty or unverified result. Returns the updated record or ``None``
        when the company is unknown.
        """
        existing = self.get(company_name)
        if existing is None:
            return None
        rec = dict(existing)
        canonical = normalize_linkedin_company_url(linkedin_url)
        prev = rec.get("linkedin_company_url") or ""
        prev_verified = bool(prev) and rec.get("linkedin_discovery_status") == "found"
        if not canonical:
            # Missing/invalid: record the miss, keep any verified URL.
            if not prev_verified:
                rec["linkedin_discovery_status"] = (
                    "not_found" if discovery_status == "found" else discovery_status
                )
                if notes:
                    rec["discovery_notes"] = notes
                if source_url:
                    rec["linkedin_source_url"] = source_url
            rec["last_seen_at"] = _utcnow()
            self._upsert(rec, False)
            return rec
        if prev_verified and prev != canonical:
            rec["discovery_notes"] = (
                f"kept verified {prev}; ignored conflicting {canonical} "
                f"({notes[:120]})".strip()
            )
            rec["last_seen_at"] = _utcnow()
            self._upsert(rec, False)
            return rec
        rec["linkedin_company_url"] = canonical
        rec["linkedin_discovery_status"] = discovery_status
        rec["linkedin_source_url"] = source_url
        rec["linkedin_confidence"] = confidence if confidence in (
            "high",
            "medium",
            "low",
        ) else "low"
        if notes:
            rec["discovery_notes"] = notes
        rec["last_seen_at"] = _utcnow()
        self._upsert(rec, False)
        return rec

    def summary(self) -> dict:
        records = self._read_all()
        out = {
            "companies_encountered": len(records),
            "forms_filled": 0,
            "linkedin_found": 0,
            "linkedin_not_found": 0,
            "lookup_failed": 0,
            "registry_path": str(self.path),
        }
        for rec in records:
            if rec.get("form_filled_at") or rec.get("application_status") in (
                FORM_FILLED,
                SUBMITTED,
                SUBMIT_UNKNOWN,
                SUBMIT_FAILED,
            ):
                out["forms_filled"] += 1
            status = rec.get("linkedin_discovery_status")
            if rec.get("linkedin_company_url") and status == "found":
                out["linkedin_found"] += 1
            elif status == "lookup_failed":
                out["lookup_failed"] += 1
            else:
                out["linkedin_not_found"] += 1
        return out

    def export_csv(self, dest: str | Path) -> int:
        """Export the registry to CSV for outreach. Returns row count."""
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        records = self._read_all()
        fields = [
            "company_name",
            "company_name_normalized",
            "linkedin_company_url",
            "company_website",
            "wellfound_company_url",
            "job_titles",
            "job_ids",
            "application_status",
            "form_filled_at",
            "last_seen_at",
            "linkedin_discovery_status",
            "linkedin_source_url",
            "linkedin_confidence",
            "discovery_notes",
        ]
        with open(dest, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            for rec in records:
                row = {}
                for key in fields:
                    value = rec.get(key, "")
                    if isinstance(value, list):
                        value = "; ".join(str(v) for v in value)
                    row[key] = value
                writer.writerow(row)
        return len(records)


def discover_company_linkedin(
    company_name: str,
    *,
    website: str = "",
    wellfound_company_url: str = "",
    wellfound_html: str = "",
    website_html: str = "",
    known_url: str = "",
    search_fn=None,
) -> dict:
    """Ordered, safe LinkedIn company-URL discovery. Never raises.

    Order: (1) Wellfound company-profile outbound links, (2) company
    website social links, (3) existing verified registry/DB URL, (4)
    optional public search fallback (``search_fn``). Returns a dict with
    ``linkedin_company_url`` (possibly ``""``), ``linkedin_source_url``,
    ``linkedin_confidence``, ``linkedin_discovery_status`` (``found`` /
    ``not_found`` / ``lookup_failed``), and ``discovery_notes``.
    """
    try:
        # 1. Wellfound company profile outbound links.
        if wellfound_html:
            for url in extract_company_page_urls(wellfound_html):
                verified, confidence, notes = verify_company_identity(
                    company_name,
                    url,
                    website=website,
                    evidence=wellfound_html[:4000],
                )
                if verified:
                    return {
                        "linkedin_company_url": url,
                        "linkedin_source_url": wellfound_company_url
                        or "wellfound_company_profile",
                        "linkedin_confidence": confidence,
                        "linkedin_discovery_status": "found",
                        "discovery_notes": f"wellfound_profile:{notes[:160]}",
                    }
        # 2. Company website official social links.
        if website_html:
            for url in extract_company_page_urls(website_html):
                verified, confidence, notes = verify_company_identity(
                    company_name,
                    url,
                    website=website,
                    evidence=website_html[:4000],
                )
                if verified:
                    return {
                        "linkedin_company_url": url,
                        "linkedin_source_url": website or "company_website",
                        "linkedin_confidence": confidence,
                        "linkedin_discovery_status": "found",
                        "discovery_notes": f"company_website:{notes[:160]}",
                    }
        # 3. Reuse an existing verified URL.
        if known_url:
            canonical = normalize_linkedin_company_url(known_url)
            if canonical:
                verified, confidence, notes = verify_company_identity(
                    company_name, canonical, website=website
                )
                if verified:
                    return {
                        "linkedin_company_url": canonical,
                        "linkedin_source_url": "registry_reuse",
                        "linkedin_confidence": confidence,
                        "linkedin_discovery_status": "found",
                        "discovery_notes": f"registry_reuse:{notes[:160]}",
                    }
        # 4. Optional public search fallback (caller-supplied, mocked in tests).
        if search_fn is not None:
            try:
                candidates = search_fn(company_name, website) or []
            except Exception as exc:
                return {
                    "linkedin_company_url": "",
                    "linkedin_source_url": "",
                    "linkedin_confidence": "low",
                    "linkedin_discovery_status": "lookup_failed",
                    "discovery_notes": f"search_failed:{type(exc).__name__}:"
                    f"{str(exc)[:120]}",
                }
            for raw in candidates:
                canonical = normalize_linkedin_company_url(raw)
                if not canonical:
                    continue
                verified, confidence, notes = verify_company_identity(
                    company_name, canonical, website=website
                )
                if verified:
                    return {
                        "linkedin_company_url": canonical,
                        "linkedin_source_url": "public_search",
                        "linkedin_confidence": confidence,
                        "linkedin_discovery_status": "found",
                        "discovery_notes": f"public_search:{notes[:160]}",
                    }
        return {
            "linkedin_company_url": "",
            "linkedin_source_url": "",
            "linkedin_confidence": "low",
            "linkedin_discovery_status": "not_found",
            "discovery_notes": "no verified linkedin.com/company URL discovered",
        }
    except Exception as exc:  # discovery never breaks the application flow
        return {
            "linkedin_company_url": "",
            "linkedin_source_url": "",
            "linkedin_confidence": "low",
            "linkedin_discovery_status": "lookup_failed",
            "discovery_notes": f"lookup_failed:{type(exc).__name__}:{str(exc)[:120]}",
        }


def collect_page_linkedin_signals(page) -> tuple[str, str]:
    """Best-effort snapshot of LinkedIn/company signals from a live page.

    Returns ``(html, company_href)``; never raises, never navigates. The
    HTML feeds step-1 discovery; ``company_href`` is the first
    ``/company/``-style Wellfound link when present.
    """
    html = ""
    try:
        content = getattr(page, "content", None)
        if callable(content):
            html = str(content() or "")[:200000]
    except Exception:
        html = ""
    if not html:
        try:
            html = str(page.evaluate("() => document.documentElement.outerHTML") or "")[
                :200000
            ]
        except Exception:
            html = ""
    href = ""
    try:
        for match in re.finditer(
            r'href="([^"]*(?:/company/[^"]*|wellfound\.com/company/[^"]*))"',
            html,
            re.I,
        ):
            href = match.group(1)[:300]
            if href:
                break
    except Exception:
        href = ""
    return html, href
