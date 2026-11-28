from __future__ import annotations

import json
import os
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator
from urllib.parse import (
    parse_qs,
    quote,
    urlencode,
    urlparse,
)

from playwright.sync_api import Page

from apps.jobboards.remote_filter import (
    check_job_remote,
    extract_remote_region,
)
from apps.jobboards.rate_limit import SourceRateLimiter, SourceRateLimited


# ============================================================
# Constants
# ============================================================

JOB_TYPE_CODES = {
    "Full-time": "F",
    "Part-time": "P",
    "Contract": "C",
    "Internship": "I",
    "Temporary": "T",
}

SEARCH_BASE = (
    "https://www.linkedin.com/jobs/search/"
)

JOB_LINK_SELECTOR = (
    "a[href*='/jobs/view/'],"
    "a[href*='currentJobId='],"
    "a[href*='currentJobID=']"
)

# Modern LinkedIn two-pane search renders one card per result.
# The markup changed over time: older DOM used
#   div.job-card-container[data-job-id];
# current DOM (verified Oct 2026 snapshots) uses obfuscated CSS-module
# classes with NO data-job-id attributes, and card anchors point at
#   /jobs/search-results/?currentJobId=<id>&...
# so every extractor below must treat currentJobId links as first-class
# job references, never /jobs/view/ only.
JOB_CARD_SELECTOR = (
    "div.job-card-container[data-job-id]"
)

# /jobs/search-results/ layout (verified live 2026-11-28): result cards
# are role=button divs whose componentkey carries the job id; the list
# has no /jobs/view/ anchors, so the link extractor only ever saw the
# selected job's detail-pane links ("Job results detected: 2").
COMPONENT_CARD_SELECTOR = (
    "div[role='button'][componentkey^='job-card-component-ref-']"
)
_COMPONENT_KEY_RE = re.compile(r"job-card-component-ref-(\d+)")

# LinkedIn Jobs landing page (https://www.linkedin.com/jobs/). Used as
# the discovery entry point: it validates the session before any search
# navigation and matches the documented workflow.
JOBS_HOME_URL = "https://www.linkedin.com/jobs/"

# LinkedIn serves ~25 results per `start` offset on /jobs/search/.
PAGE_SIZE = 25

# ============================================================
# Job-detail enrichment selectors (semantic first, fallbacks after)
# ============================================================
#
# LinkedIn's job detail pane has changed markup repeatedly: legacy
# `.jobs-description__content`, then the fully obfuscated inner-text
# DOM (verified live Nov 2026: every class on the detail page is an
# `i0l*` CSS-module token, `article`/`div[class*='description']` match
# nothing). The first locator that renders wins; text is gathered from
# all matches so multi-section descriptions concatenate. These are
# discovery-time hints only — the application agent re-detects the
# live DOM itself.
JOB_DETAIL_SELECTORS = (
    # Stable stable hook surviving the obfuscated-class rollout: the
    # description body lives inside this testid'd span (sandboxed
    # <p> inside, full text from load — verified on /jobs/view/<id>).
    "span[data-testid='expandable-text-box']",
    "div.jobs-description__content",
    "div.jobs-box__html-content",
    "div[class*='jobs-description']",
    "div[class*='description']",
    "section[data-view-name*='job']",
    "article",
)

# "Posted 2 days ago" / "2 days ago" / "Posted 19 hours ago"
POSTED_AGE_RE = re.compile(
    r"(?:Posted\s+)?(\d+\s+(?:hours?|days?|weeks?|months?|minutes?)\s+ago)",
    re.I,
)

# "10 applicants" / "25 people have applied" style footer text.
APPLICANTS_RE = re.compile(
    r"(\d+[\d,]*\s+(?:applicants?|people have applied))",
    re.I,
)

# Upper bound for a single extracted description (defensive: a broken
# page can embed enormous text blobs; bounded diagnostics elsewhere).
MAX_DESCRIPTION_CHARS = 40_000


# ============================================================
# Data model
# ============================================================


@dataclass
class JobCard:
    job_id: str
    title: str
    company: str
    url: str
    salary_text: str = ""
    parsed_salary: float | None = None
    search_keyword: str = ""
    location: str = ""
    remote: bool = False
    remote_region: str = ""
    # True when the search-result card itself advertises Easy Apply.
    # Used for ranking/prioritisation only; the detail page is still
    # the source of truth at application time.
    list_easy_apply: bool = True
    # Optional discovery-time enrichment (populated only when the
    # detail page is actually opened). Missing information stays ""
    # — never invented.
    job_description: str = ""
    posted_text: str = ""
    applicants_text: str = ""
    enriched: bool = False

Job = JobCard


# ============================================================
# URL
# ============================================================


# ============================================================
# LinkedIn search filter constants
# ============================================================

# Experience level codes: f_E
# 1=Internship, 2=Entry level, 3=Associate, 4=Mid-Senior, 5=Director, 6=Executive
EXPERIENCE_LEVEL_CODES = {
    "internship": "1",
    "entry": "2",
    "associate": "3",
    "mid_senior": "4",
    "director": "5",
    "executive": "6",
}

# Salary buckets (f_SBI) - LinkedIn uses annual USD
# 1=$40k, 2=$60k, 3=$80k, 4=$100k, 5=$120k, 6=$140k, 7=$160k, 8=$180k, 9=$200k+
SALARY_BUCKETS = {
    40000: "1",
    60000: "2",
    80000: "3",
    100000: "4",
    120000: "5",
    140000: "6",
    160000: "7",
    180000: "8",
    200000: "9",
}

# Date posted: f_TPR
# r86400=24h, r604800=week, r2592000=month
DATE_POSTED_CODES = {
    "24h": "r86400",
    "week": "r604800",
    "month": "r2592000",
}

# Workplace type: f_WT
# 1=On-site, 2=Remote, 3=Hybrid
WORKPLACE_TYPE_CODES = {
    "on_site": "1",
    "remote": "2",
    "hybrid": "3",
}

# Industry codes (f_I) - common tech industries
# Note: "software" and "internet" both map to 96 on LinkedIn
INDUSTRY_CODES = {
    "technology": "4",
    "software": "96",
    "internet": "96",
    "information_technology": "4",
    "computer_software": "96",
}


KEYWORD_SCHEDULER_PATH = Path("data/keyword_scheduler.json")
MAX_KEYWORD_STATS = 1000


@dataclass
class KeywordStats:
    """Statistics for a search keyword."""
    keyword: str
    last_used: float = 0.0
    times_used: int = 0
    new_jobs: int = 0
    duplicate_jobs: int = 0
    total_jobs: int = 0

    @property
    def unique_job_ratio(self) -> float:
        if self.total_jobs == 0:
            return 0.0
        return self.new_jobs / self.total_jobs

    @property
    def time_since_last_used(self) -> float:
        if self.last_used == 0:
            return float('inf')
        return time.monotonic() - self.last_used


class KeywordScheduler:
    """Scheduler for search keyword selection.
    
    Selects keywords based on:
    - Avoiding immediate repetition
    - Preferring keywords not recently used
    - Preferring keywords with high unique job yield
    - Penalizing keywords with high duplicate rates
    """
    
    def __init__(self, rng=None):
        self.keyword_stats: dict[str, KeywordStats] = {}
        self.rng = rng or random
        self._last_selected: str | None = None
    
    def record_keyword_result(self, keyword: str, new_jobs: int, duplicate_jobs: int) -> None:
        """Record the result of a keyword search."""
        if keyword not in self.keyword_stats:
            self.keyword_stats[keyword] = KeywordStats(keyword=keyword)
        
        stats = self.keyword_stats[keyword]
        stats.last_used = time.monotonic()
        stats.times_used += 1
        stats.new_jobs += new_jobs
        stats.duplicate_jobs += duplicate_jobs
        stats.total_jobs += new_jobs + duplicate_jobs
    
    def select_next_keyword(self, available_keywords: list[str]) -> str:
        """Select the next keyword to search.
        
        Selection criteria:
        1. Never immediately repeat the same keyword
        2. Prefer keywords with higher unique job ratio
        3. Prefer keywords not used recently
        4. Use randomness for exploration (injectable RNG for testing)
        """
        if not available_keywords:
            raise ValueError("No available keywords")
        
        # Filter out the last selected keyword to avoid immediate repetition
        candidates = [kw for kw in available_keywords if kw != self._last_selected]
        if not candidates:
            candidates = available_keywords
        
        # Score each candidate
        scored_candidates = []
        now = time.monotonic()
        
        for kw in candidates:
            stats = self.keyword_stats.get(kw, KeywordStats(keyword=kw))
            
            # Base score from unique job ratio (0-1)
            unique_ratio = stats.unique_job_ratio
            
            # Recency bonus: prefer keywords not used recently
            # Max bonus of 1.0 for keywords never used or used long ago
            if stats.last_used == 0:
                recency_bonus = 1.0
            else:
                hours_since = (now - stats.last_used) / 3600
                recency_bonus = min(1.0, hours_since / 24)  # Full bonus after 24 hours
            
            # Usage penalty: slightly penalize heavily used keywords
            usage_penalty = min(0.3, stats.times_used * 0.05)
            
            # Combined score (higher is better)
            score = unique_ratio + recency_bonus - usage_penalty
            
            scored_candidates.append((kw, score, stats))
        
        # Sort by score descending
        scored_candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Use weighted random selection from top candidates for exploration
        # Take top 3 or all if fewer
        top_n = min(3, len(scored_candidates))
        top_candidates = scored_candidates[:top_n]
        
        if len(top_candidates) == 1:
            selected = top_candidates[0][0]
        else:
            # Weighted random selection
            weights = [max(0.1, c[1]) for c in top_candidates]
            selected = self.rng.choices(
                [c[0] for c in top_candidates],
                weights=weights,
                k=1
            )[0]
        
        self._last_selected = selected
        return selected

    def save(self, path: str | Path = KEYWORD_SCHEDULER_PATH) -> None:
        """Persist keyword stats to disk atomically."""
        try:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)

            # Apply bounds: keep only most recently used keywords
            stats_list = list(self.keyword_stats.values())
            if len(stats_list) > MAX_KEYWORD_STATS:
                # Sort by last_used descending, keep top MAX_KEYWORD_STATS
                stats_list.sort(key=lambda s: s.last_used, reverse=True)
                stats_list = stats_list[:MAX_KEYWORD_STATS]
                self.keyword_stats = {s.keyword: s for s in stats_list}

            data = {
                "version": 1,
                "saved_at": time.time(),
                "keyword_stats": [
                    {
                        "keyword": s.keyword,
                        "last_used": s.last_used,
                        "times_used": s.times_used,
                        "new_jobs": s.new_jobs,
                        "duplicate_jobs": s.duplicate_jobs,
                        "total_jobs": s.total_jobs,
                    }
                    for s in self.keyword_stats.values()
                ],
            }

            tmp_path = path.with_suffix(path.suffix + ".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        except Exception as exc:
            print(f"[keyword_scheduler] Save failed: {type(exc).__name__}: {exc}")

    @classmethod
    def load(cls, path: str | Path = KEYWORD_SCHEDULER_PATH, rng=None) -> "KeywordScheduler":
        """Load keyword stats from disk, returning a new scheduler instance."""
        scheduler = cls(rng=rng)
        try:
            path = Path(path)
            if not path.exists():
                return scheduler

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, dict) or "keyword_stats" not in data:
                return scheduler

            for item in data.get("keyword_stats", []):
                if not isinstance(item, dict) or "keyword" not in item:
                    continue
                stats = KeywordStats(
                    keyword=item.get("keyword", ""),
                    last_used=item.get("last_used", 0.0),
                    times_used=item.get("times_used", 0),
                    new_jobs=item.get("new_jobs", 0),
                    duplicate_jobs=item.get("duplicate_jobs", 0),
                    total_jobs=item.get("total_jobs", 0),
                )
                if stats.keyword:
                    scheduler.keyword_stats[stats.keyword] = stats

        except (json.JSONDecodeError, OSError, KeyError, TypeError) as exc:
            print(f"[keyword_scheduler] Load failed: {type(exc).__name__}: {exc}")
        return scheduler




def _salary_to_bucket(min_salary: float) -> str | None:
    """Convert min_salary (annual INR) to LinkedIn salary bucket."""
    # Convert INR to USD (roughly 1 USD = 83 INR)
    usd = min_salary / 83
    for threshold, bucket in sorted(SALARY_BUCKETS.items()):
        if usd >= threshold:
            continue
        return bucket
    return "9"  # $200k+


def _experience_levels_to_codes(levels: list[str]) -> list[str]:
    """Convert experience level names to LinkedIn codes."""
    codes = []
    for level in levels:
        level_lower = level.lower().replace(" ", "_").replace("-", "_")
        if level_lower in EXPERIENCE_LEVEL_CODES:
            codes.append(EXPERIENCE_LEVEL_CODES[level_lower])
    return codes


def build_search_url(
    keyword: str,
    location: str,
    job_types: list[str],
    easy_apply_only: bool,
    min_salary: float = 0,
    experience_levels: list[str] | None = None,
    date_posted: str | None = None,
    workplace_types: list[str] | None = None,
    industries: list[str] | None = None,
    start: int = 0,
    remote_only: bool = True,
) -> str:
    params: dict[str, str] = {
        "keywords": keyword,
        "location": location,
    }

    # --------------------------------------------------------
    # Job type
    # --------------------------------------------------------
    codes = [
        JOB_TYPE_CODES[job_type]
        for job_type in job_types
        if job_type in JOB_TYPE_CODES
    ]

    if codes:
        params["f_JT"] = ",".join(codes)

    # --------------------------------------------------------
    # Workplace type
    # Explicit workplace_types take priority.
    # Otherwise use the remote_only setting from Admin config.
    # --------------------------------------------------------
    if workplace_types:
        wt_codes = [
            WORKPLACE_TYPE_CODES[wt]
            for wt in workplace_types
            if wt in WORKPLACE_TYPE_CODES
        ]

        if wt_codes:
            params["f_WT"] = ",".join(wt_codes)

    elif remote_only:
        params["f_WT"] = "2"

    # --------------------------------------------------------
    # Native LinkedIn Easy Apply filter
    # --------------------------------------------------------
    if easy_apply_only:
        params["f_AL"] = "true"

    # --------------------------------------------------------
    # Salary
    # Currently disabled because min_salary is in INR while
    # LinkedIn's salary filter uses USD buckets.
    # --------------------------------------------------------
    # if min_salary > 0:
    #     bucket = _salary_to_bucket(min_salary)
    #     if bucket:
    #         params["f_SBI"] = bucket

    # --------------------------------------------------------
    # Experience level
    # --------------------------------------------------------
    if experience_levels:
        exp_codes = _experience_levels_to_codes(
            experience_levels
        )

        if exp_codes:
            params["f_E"] = ",".join(exp_codes)

    # --------------------------------------------------------
    # Date posted
    # --------------------------------------------------------
    if date_posted and date_posted in DATE_POSTED_CODES:
        params["f_TPR"] = DATE_POSTED_CODES[date_posted]

    # --------------------------------------------------------
    # Industry
    # --------------------------------------------------------
    if industries:
        ind_codes = list(
            dict.fromkeys(
                INDUSTRY_CODES[ind]
                for ind in industries
                if ind in INDUSTRY_CODES
            )
        )

        if ind_codes:
            params["f_I"] = ",".join(ind_codes)

    # --------------------------------------------------------
    # Pagination
    # --------------------------------------------------------
    if start > 0:
        params["start"] = str(int(start))

    query = urlencode(
        params,
        quote_via=quote,
    )

    return f"{SEARCH_BASE}?{query}"


# ============================================================
# Salary
# ============================================================


def parse_salary(
    text: str,
) -> float | None:

    if not text:
        return None

    cleaned = (
        text
        .replace(",", "")
        .replace("₹", "")
        .replace("$", "")
        .replace("INR", "")
        .strip()
    )

    match = re.search(
        r"(?<![\w.])"
        r"(\d+(?:\.\d+)?)"
        r"\s*"
        r"(K|M|L|LPA)?"
        r"(?:\s*/?\s*"
        r"(yr|year|month|mo|hr|hour))?",
        cleaned,
        re.I,
    )

    if not match:
        return None

    try:
        number = float(
            match.group(1)
        )
    except (
        TypeError,
        ValueError,
    ):
        return None

    multiplier = (
        match.group(2) or ""
    ).lower()

    if multiplier == "k":
        number *= 1_000

    elif multiplier == "m":
        number *= 1_000_000

    elif multiplier in {
        "l",
        "lpa",
    }:
        number *= 100_000

    period = (
        match.group(3) or "yr"
    ).lower()

    if period in {
        "hr",
        "hour",
    }:
        number *= 40 * 52

    elif period in {
        "month",
        "mo",
    }:
        number *= 12

    return number


# ============================================================
# Job ID
# ============================================================


def _job_id_from_href(
    href: str,
) -> str | None:

    if not href:
        return None

    match = re.search(
        r"/jobs/view/(\d+)",
        href,
    )

    if match:
        return match.group(1)

    parsed = urlparse(href)

    params = parse_qs(
        parsed.query
    )

    for key in (
        "currentJobId",
        "currentJobID",
        "jobId",
        "job_id",
    ):

        values = params.get(
            key,
            [],
        )

        if not values:
            continue

        match = re.search(
            r"\d+",
            values[0],
        )

        if match:
            return match.group(0)

    return None


# ============================================================
# Direct job URL
# ============================================================


def _direct_job_url(
    job_id: str,
) -> str:

    return (
        "https://www.linkedin.com/jobs/view/"
        f"{job_id}/"
    )


# ============================================================
# Card-meta helpers (pure functions)
# ============================================================


def extract_posted_text(
    text: str,
) -> str:
    """Return the first posting-age phrase in card text, or "".

    Handles "Posted 2 days ago" and the doubled "2 days ago" tail the
    current DOM appends. Missing information stays "" — never invented.
    """
    if not text:
        return ""

    match = POSTED_AGE_RE.search(text)

    return match.group(1) if match else ""


def extract_applicants_text(
    text: str,
) -> str:
    """Return an applicant-count phrase from detail text, or ""."""
    if not text:
        return ""

    match = APPLICANTS_RE.search(text)

    return match.group(1) if match else ""


def header_meta_from_detail(
    body_text: str,
    job_title_hint: str,
) -> dict[str, str]:
    """Recover company/location from the detail-page header block.

    Verified live detail layout (Oct 2026, f_AL search): the visible
    body leads with chrome, then the job header as separate lines —
    company line, exact title line, then "Location · Posted · N
    applicants". Only the exact title line anchors recovery; anything
    missing stays "" — never invented. Pure function (unit-testable).
    """
    meta = {"company": "", "location": ""}

    if not body_text or not job_title_hint:
        return meta

    lines = [
        line.strip()
        for line in body_text.splitlines()
        if line.strip()
    ]
    hint = job_title_hint.strip()

    for index, line in enumerate(lines[:40]):

        if line != hint:
            continue

        if index > 0:
            meta["company"] = lines[index - 1][:160]

        if index + 1 < len(lines):
            meta_line = lines[index + 1][:100]
            # "India · 2 days ago · Over 100 applicants" — the
            # location is the first segment that is neither a
            # posted-age nor an applicant phrase.
            for segment in meta_line.split(" · "):
                segment = segment.strip()
                if not segment:
                    continue
                if (
                    POSTED_AGE_RE.search(segment)
                    or APPLICANTS_RE.search(segment)
                ):
                    continue
                meta["location"] = segment[:100]
            break

    return meta


def _extract_description_by_heading(page: Page) -> str:
    """Structure fallback for fully-obfuscated detail DOM.

    Verified live (Oct/Nov 2026): the detail body is an H2 reading
    "About the job" whose ancestor container carries the description
    text; every class on the page is an ``i0l*`` token. Walks up from
    the heading until an ancestor holds substantial text beyond the
    heading itself, and strips the heading line. Read-only; any
    failure returns "" so the caller's guarded loop stays intact.
    """
    try:
        raw = page.evaluate(
            """
() => {
  const headings = [...document.querySelectorAll('h1, h2, h3')];
  const heading = headings.find(
    (el) => /about this job|about the job|job description/i.test(
      (el.innerText || '').trim()
    )
  );
  if (!heading) return '';
  const headingText = (heading.innerText || '').trim();

  let node = heading.parentElement;
  for (let depth = 0; node && depth <= 3; depth++) {
    const t = (node.innerText || '').trim();
    if (t.length > headingText.length + 120) {
      // The ancestor re-embeds the heading line; return only the
      // body after it when possible.
      const body = t.startsWith(headingText)
        ? t.slice(headingText.length)
        : t;
      return body.trim() || t;
    }
    node = node.parentElement;
  }
  return '';
}
"""
        )
    except Exception:
        return ""

    return (raw or "").strip()


def _clean_description(
    text: str,
) -> str:
    """Collapse presentation whitespace out of a description blob."""
    if not text:
        return ""

    cleaned = re.sub(
        r"[ \t\u00a0]+",
        " ",
        text,
    )

    cleaned = re.sub(
        r"\n{3,}",
        "\n\n",
        cleaned,
    )

    return cleaned.strip()[:MAX_DESCRIPTION_CHARS]


# ============================================================
# Title cleanup
# ============================================================


def _clean_title(
    text: str,
) -> str:

    text = re.sub(
        r"\s+",
        " ",
        text,
    ).strip()

    bad_prefixes = (
        "try premium",
        "linkedin",
        "jobs",
    )

    lowered = text.lower()

    for prefix in bad_prefixes:

        if lowered.startswith(
            prefix
        ):
            return ""

    return text


# ============================================================
# Search link parser
# ============================================================


def _split_doubled_card_text(
    text: str,
) -> tuple[str, str]:
    """Split search-card text "Title Title Company • Location meta".

    LinkedIn renders the title twice (second copy sometimes truncated),
    then company/location/meta glued with " • ". Returns (title, company);
    company may be "" when the text carries no repeat structure.
    Pure function.
    """
    text = re.sub(
        r"\(Verified job\)",
        "",
        text or "",
        flags=re.I,
    )
    text = re.sub(r"\s+", " ", text).strip()

    toks = text.split(" ")
    title_toks: list[str] = []
    rest_toks: list[str] = []

    # Longest repeated token-prefix wins (handles truncated 2nd copy).
    best_k = 0
    best_m = 0
    for k in range(1, len(toks) // 2 + 1):
        m = min(k, len(toks) - k)
        if m >= 2 and toks[:m] == toks[k:k + m]:
            best_k, best_m = k, m

    if best_k:
        title_toks = toks[:best_k]
        rest_toks = toks[best_k + best_m:]
    else:
        # No repeat structure: single title + company glued together,
        # separable only at the " • " boundary.
        head = text.split(" • ")[0].strip()
        return head, ""

    title = " ".join(title_toks).split(" • ")[0].strip()
    rest = " ".join(rest_toks)
    company = rest.split(" • ")[0].strip()
    # Cut company at known meta markers.
    company = re.split(
        r"You'?d be a top applicant|Posted |Be an early applicant|"
        r"Easy Apply|Actively hiring|Promoted|Applicants",
        company,
        maxsplit=1,
        flags=re.I,
    )[0].strip(" ,·-|")
    return title, company[:160]


def _parse_search_link(
    link: dict[str, str],
    keyword: str,
) -> JobCard | None:

    href = link.get(
        "href",
        "",
    )

    # Accept direct /jobs/view/<id> links AND search-results links
    # carrying ?currentJobId=<id> (current LinkedIn DOM).
    job_id = _job_id_from_href(
        href
    )

    if not job_id:
        return None

    text = re.sub(
        r"\s+",
        " ",
        link.get(
            "text",
            "",
        ),
    ).strip()

    if not text:
        return None

    # Search-results anchors pack "Title Title Company • Location meta"
    # into one string. Recover title AND company from the repeat structure.
    title_raw, company_guess = _split_doubled_card_text(text)

    # Current-DOM cards embed their meta row ("Promoted · Be an early
    # applicant · Easy Apply · Posted 2 days ago") in the anchor text,
    # which _split_doubled_card_text strips from the title. Classify on
    # the FULL anchor text before the substitution.
    list_easy_apply = "easy apply" in text.lower()

    posted = extract_posted_text(text)

    text = title_raw.split(" • ")[0].strip()

    title = _clean_title(
        text
    )

    if not title:
        return None

    salary_match = re.search(
        r"(?:₹|\$|INR)?\s*"
        r"\d+(?:[.,]\d+)?"
        r"(?:\s*(?:K|M|L|LPA))?"
        r"(?:\s*/?\s*"
        r"(?:yr|year|month|mo|hr|hour))?",
        text,
        re.I,
    )

    salary_text = (
        salary_match.group(0)
        if salary_match
        else ""
    )

    # We intentionally do not derive company from arbitrary
    # search-link text — except the structured "Title Title Company"
    # repeat LinkedIn itself renders (see _split_doubled_card_text),
    # which carries the company explicitly.
    company = _clean_company(company_guess)

    return JobCard(
        job_id=job_id,
        title=title[:200],
        company=company[:160],
        url=_direct_job_url(
            job_id
        ),
        salary_text=salary_text,
        parsed_salary=parse_salary(
            salary_text
        ),
        search_keyword=keyword,
        list_easy_apply=list_easy_apply,
        posted_text=posted,
    )


# ============================================================
# Job-card parsing (modern two-pane search)
# ============================================================


def _clean_company(
    text: str,
) -> str:

    text = re.sub(
        r"\s+",
        " ",
        text or "",
    ).strip()

    # Card subtitles sometimes include a trailing " logo" fragment
    # from the company logo alt text.
    text = re.sub(
        r"\s+logo\s*$",
        "",
        text,
        flags=re.I,
    ).strip()

    return text[:160]


def _card_to_job(
    card: dict[str, str],
    keyword: str,
) -> JobCard | None:
    """Convert one raw job-card dict into a JobCard.

    Expected keys: job_id, title, company, location, href, footer.
    Pure function — unit-testable without a browser.
    """

    job_id = (card.get("job_id") or "").strip()

    if not job_id or not job_id.isdigit():
        return None

    title = _clean_title(card.get("title", ""))

    # Live card titles append LinkedIn trust badges as text
    # ("Data Engineer with verification").
    title = re.sub(
        r"\s+with verification\s*$",
        "",
        title,
        flags=re.I,
    ).strip()

    if not title:
        return None

    company = _clean_company(card.get("company", ""))
    location = re.sub(r"\s+", " ", card.get("location", "") or "").strip()[:160]
    remote, remote_region = extract_remote_region(title, location)
    footer = (card.get("footer") or "").lower()

    salary_match = re.search(
        r"(?:₹|\$|INR)?\s*"
        r"\d+(?:[.,]\d+)?"
        r"(?:\s*(?:K|M|L|LPA))?"
        r"(?:\s*/?\s*"
        r"(?:yr|year|month|mo|hr|hour))?",
        f"{card.get('title', '')} {footer}",
        re.I,
    )

    salary_text = (
        salary_match.group(0)
        if salary_match
        else ""
    )

    return JobCard(
        job_id=job_id,
        title=title[:200],
        company=company,
        url=_direct_job_url(job_id),
        salary_text=salary_text,
        parsed_salary=parse_salary(salary_text),
        search_keyword=keyword,
        location=location,
        remote=remote,
        remote_region=remote_region,
        list_easy_apply=("easy apply" in footer),
    )


# ============================================================
# DOM extraction
# ============================================================


def _parse_component_card(job_id: str, text: str) -> dict[str, str] | None:
    """Parse a search-results card's innerText into the raw card dict.

    Live shape: "Selected, Full Stack Developer (Verified job)\n
    Full Stack Developer \n\nDeloitte\n\nBengaluru (Hybrid)\n\n…".
    """
    lines: list[str] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^selected,\s*", "", line, flags=re.I)
        line = re.sub(r"\s*\((verified job|promoted)\)\s*$", "", line, flags=re.I).strip()
        if line and (not lines or line != lines[-1]):
            lines.append(line)
    if not job_id or len(lines) < 2:
        return None
    return {
        "job_id": job_id,
        "title": lines[0],
        "company": lines[1],
        "location": lines[2] if len(lines) > 2 else "",
        "footer": text or "",
    }


def _extract_component_cards(page: Page) -> list[dict[str, str]]:
    try:
        raw = page.evaluate(
            """(sel) => [...document.querySelectorAll(sel)].map(el => ({
                key: el.getAttribute('componentkey') || '',
                text: el.innerText || '',
            }))""",
            COMPONENT_CARD_SELECTOR,
        )
    except Exception:
        return []
    cards: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw or []:
        match = _COMPONENT_KEY_RE.search(str(item.get("key", "")))
        if not match or match.group(1) in seen:
            continue
        card = _parse_component_card(match.group(1), str(item.get("text", "")))
        if card:
            seen.add(match.group(1))
            cards.append(card)
    return cards


def _extract_job_cards(
    page: Page,
) -> list[dict[str, str]]:
    """Extract structured job cards from the two-pane search list.

    Each card carries its own title/company/location, which the old
    bare-link extractor could not provide.
    """

    cards = page.locator(JOB_CARD_SELECTOR)

    try:
        count = cards.count()
    except Exception:
        return []

    result: list[dict[str, str]] = []

    for index in range(count):
        card = cards.nth(index)

        try:
            job_id = (card.get_attribute("data-job-id") or "").strip()

            if not job_id:
                continue

            title_node = card.locator(
                "a.job-card-container__link"
            ).first

            try:
                title = (
                    title_node.get_attribute("aria-label")
                    or title_node.inner_text(timeout=1000)
                    or ""
                )
            except Exception:
                title = ""

            company = ""
            try:
                company_node = card.locator(
                    ".artdeco-entity-lockup__subtitle"
                ).first
                if company_node.count():
                    company = company_node.inner_text(timeout=1000) or ""
            except Exception:
                pass

            location = ""
            try:
                caption_node = card.locator(
                    ".artdeco-entity-lockup__caption"
                ).first
                if caption_node.count():
                    location = caption_node.inner_text(timeout=1000) or ""
            except Exception:
                pass

            footer = ""
            try:
                footer = card.inner_text(timeout=1000) or ""
            except Exception:
                pass

            if not (title or "").strip():
                continue

            result.append(
                {
                    "job_id": job_id,
                    "title": title,
                    "company": company,
                    "location": location,
                    "footer": footer,
                }
            )

        except Exception:
            continue

    known = {card["job_id"] for card in result}
    result.extend(card for card in _extract_component_cards(page) if card["job_id"] not in known)
    return result


def _extract_job_links(
    page: Page,
) -> list[dict[str, str]]:

    links = page.locator(
        JOB_LINK_SELECTOR
    )

    result: list[
        dict[str, str]
    ] = []

    for index in range(
        links.count()
    ):

        link = links.nth(
            index
        )

        try:

            if not link.is_visible():
                continue

            href = (
                link.get_attribute(
                    "href"
                )
                or ""
            )

            # Accept anything carrying a parseable job id
            # (/jobs/view/<id> or ?currentJobId=<id>).
            if not _job_id_from_href(href):
                continue

            text = (
                link.inner_text(
                    timeout=1000
                )
                .strip()
            )

            if not text:
                continue

            result.append(
                {
                    "href": href,
                    "text": text,
                }
            )

        except Exception:
            continue

    return result


# Link labels that are card chrome, never a job title. Verified live
# 2026-11-28 on the /jobs/search-results/ layout: every card carries
# several ?currentJobId= links ("More", "Hybrid", "Full-time",
# "Show all") before the /jobs/view/ title link, and the first one
# used to become the job title ("More @ ").
_NON_TITLE_LINK_TEXT = re.compile(
    r"^(more|show all|show more|see more|see all|hybrid|remote|on-site|onsite|full-time|part-time|contract"
    r"|temporary|internship|volunteer|easy apply|apply|promoted|viewed|applied|saved|new|actively recruiting"
    r"|be an early applicant|\d+ (applicants?|connections?|alumni).*|.*\bago)$",
    re.I,
)


def _best_link_per_job(links: list[dict[str, str]]) -> list[dict[str, str]]:
    """Keep one link per job id: the real title link, in first-seen order."""
    order: list[str] = []
    best: dict[str, tuple[int, dict[str, str]]] = {}
    for link in links:
        job_id = _job_id_from_href(link.get("href", ""))
        text = " ".join((link.get("text") or "").split())
        if not job_id:
            continue
        if job_id not in best:
            order.append(job_id)
        first_line = (link.get("text") or "").strip().splitlines()[0].strip() if (link.get("text") or "").strip() else ""
        if len(text) < 3 or _NON_TITLE_LINK_TEXT.match(first_line):
            score = -1
        else:
            score = (2 if "/jobs/view/" in link.get("href", "") else 1)
        if job_id not in best or score > best[job_id][0]:
            best[job_id] = (score, dict(link))
    return [best[j][1] for j in order if best[j][0] > 0]


# ============================================================
# Detail-pane extraction (discovery-time enrichment)
# ============================================================


def extract_job_detail(
    page: Page,
    *,
    nav_timeout_ms: int = 20_000,
    rate_limiter: SourceRateLimiter | None = None,
    job_title_hint: str = "",
) -> dict[str, str]:
    """Extract description/posted/applicants/company/location from an
    open job-detail view.

    The caller is responsible for navigation and returning to the search
    list. Every extraction step is individually guarded: any selector
    failure leaves that field "" rather than aborting enrichment.

    ``job_title_hint`` anchors company/location recovery when the card
    itself carried only the title (title-only anchor variant): the
    detail header renders "Company / Title / Location · Posted · N
    applicants" as separate lines, and only an exact title-line match is
    trusted. Missing pieces stay "" — never invented.

    Returns a dict with keys ``job_description`` / ``posted_text`` /
    ``applicants_text`` / ``company`` / ``location``. Does NOT mutate
    JobCard — the caller merges.
    """

    detail: dict[str, str] = {
        "job_description": "",
        "posted_text": "",
        "applicants_text": "",
    }

    # ------------------------------------------------------------
    # Description: try each configured selector until one renders.
    # ------------------------------------------------------------

    for selector in JOB_DETAIL_SELECTORS:

        try:
            nodes = page.locator(selector)
            count = min(nodes.count(), 6)

            for index in range(count):
                try:
                    if not nodes.nth(index).is_visible():
                        continue

                    text = (
                        nodes.nth(index).inner_text(
                            timeout=2_000
                        )
                        or ""
                    ).strip()

                    # Prefer the longest visible match — short
                    # wrappers (e.g. an empty container) exist.
                    if len(text) > len(
                        detail["job_description"]
                    ):
                        detail["job_description"] = text

                except Exception:
                    continue

        except Exception:
            continue

        if detail["job_description"]:
            break

    # Structure fallback (obfuscated-class DOM): no configured selector
    # matched, so derive the description from the container wrapping
    # the "About the job" heading — verified against the live detail
    # page; failure keeps "" (never invented).
    if not detail["job_description"]:
        heading_fallback = _extract_description_by_heading(page)
        if (
            len(heading_fallback)
            > len(detail["job_description"])
        ):
            detail["job_description"] = heading_fallback

    detail["job_description"] = _clean_description(
        detail["job_description"]
    )

    # ------------------------------------------------------------
    # Posted age + applicant count from the visible page text.
    # ------------------------------------------------------------

    try:
        body_text = (
            page.locator("body").inner_text(
                timeout=3_000
            )
            or ""
        )
    except Exception:
        body_text = ""

    detail["posted_text"] = extract_posted_text(
        body_text
    )

    detail["applicants_text"] = extract_applicants_text(
        body_text
    )

    # Title-only-variant salvage: recover company/location from the
    # detail header only when the card could not carry them.
    detail["company"] = ""
    detail["location"] = ""
    if job_title_hint and body_text:
        try:
            meta = header_meta_from_detail(
                body_text,
                job_title_hint,
            )
            detail["company"] = meta.get("company", "")
            detail["location"] = meta.get("location", "")
        except Exception:
            pass

    if (
        rate_limiter is not None
        and body_text
    ):
        try:
            from apps.pacing.linkedin import (
                check_linkedin_page,
            )

            signal = check_linkedin_page(
                url=page.url,
                text=body_text[:8_000],
            )

            if signal.event.value != "none":
                # Surfaced by the caller; extraction only reports.
                detail["protection_event"] = (
                    signal.event.value
                )

        except Exception:
            pass

    return detail


def enrich_job_card(
    page: Page,
    job: JobCard,
    *,
    nav_timeout_ms: int = 20_000,
    restore_url: str | None = None,
    rate_limiter: SourceRateLimiter | None = None,
) -> JobCard:
    """Open a job's detail URL, extract its description, and return to
    the caller-supplied ``restore_url`` (or the job's own URL on
    failure) so the search session survives enrichment.

    -- Enrichment is ALWAYS optional-on-failure: navigation problems,
       missing selectors, or protection signals leave the JobCard
       un-enriched (``enriched=False``) without raising, so discovery
       continues with whatever cards already provided.
    """

    target = (
        restore_url
        or job.url
    )

    if not _goto_search(
        page,
        _direct_job_url(job.job_id),
        timeout_ms=nav_timeout_ms,
        settle_ms=800,
        rate_limiter=rate_limiter,
    ):
        print(
            "[search] CODE=DETAIL_NAV_FAILED detail page did not "
            f"open for job {job.job_id}; "
            "card recorded un-enriched."
        )
        return job

    detail = extract_job_detail(
        page,
        nav_timeout_ms=nav_timeout_ms,
        rate_limiter=rate_limiter,
        job_title_hint=job.title,
    )

    if detail.get("protection_event"):
        # A protection signal on the detail page is caller-visible
        # metadata; never silently swallowed, never bypassed.
        print(
            "[search] CODE=DETAIL_PROTECTION detail-page signal "
            f"({detail.get('protection_event')}) for job "
            f"{job.job_id}; card recorded un-enriched."
        )
        job.enriched = False
        job.job_description = ""
        return job

    # Title-only-variant back-fill: company/location recovered from
    # the detail header only for fields the card left empty — list
    # data is never overwritten.
    if not (job.company or "").strip() and detail.get("company"):
        job.company = detail["company"].strip()
    if not (job.location or "").strip() and detail.get("location"):
        job.location = detail["location"].strip()

    if detail.get("job_description"):
        job.job_description = detail["job_description"]
        job.posted_text = (
            detail.get("posted_text")
            or job.posted_text
        )
        job.applicants_text = detail.get(
            "applicants_text", ""
        )
        job.enriched = True
        print(
            f"[search] enriched job {job.job_id}: "
            f"description_chars={len(job.job_description)} "
            f"posted_text={job.posted_text!r} "
            f"applicants_text={job.applicants_text!r}"
        )
    else:
        # Description block absent on the detail page (selectors
        # unmatched, late lazy-load, or a variant layout). The card is
        # still recorded from list data; enrichment stays optional.
        print(
            "[search] CODE=DETAIL_NO_DESCRIPTION no description "
            f"rendered on the detail page for job {job.job_id}; "
            "card recorded un-enriched."
        )

    # Return to the search/list context the caller manages.
    if restore_url:
        _goto_search(
            page,
            restore_url,
            timeout_ms=nav_timeout_ms,
            settle_ms=800,
            rate_limiter=rate_limiter,
        )

    return job


def _is_linkedin_jobs_page(
    page: Page,
) -> bool:

    try:

        url = page.url.lower()

    except Exception:
        return False

    return (
        "linkedin.com/jobs" in url
        or "linkedin.com/jobs/search" in url
        or "linkedin.com/jobs/search-results"
        in url
        or "linkedin.com/jobs/collections"
        in url
    )


def _page_has_job_links(
    page: Page,
) -> bool:

    try:
        return (
            page.locator(JOB_LINK_SELECTOR).count() > 0
            or page.locator(COMPONENT_CARD_SELECTOR).count() > 0
        )
    except Exception:
        return False


# ============================================================
# Search navigation
# ============================================================


def _goto_search(
    page: Page,
    url: str,
    *,
    timeout_ms: int = 30_000,
    settle_ms: int = 1_500,
    rate_limiter: SourceRateLimiter | None = None,
) -> bool:
    """
    Navigate to a LinkedIn search page.

    Important:
    We do not treat DOMContentLoaded as proof that the search
    results are ready. LinkedIn renders job cards dynamically.

    Success criteria:

        navigation commits
            OR navigation times out after committing

        AND

        the browser remains on a LinkedIn jobs page

    The caller separately waits for job links.
    """

    print(
        "[search] navigating..."
    )

    response = None
    if rate_limiter:
        rate_limiter.before_request()

    try:

        response = page.goto(
            url,
            wait_until="commit",
            timeout=timeout_ms,
        )

    except Exception as exc:

        if isinstance(exc, SourceRateLimited):
            raise

        # Phase 5 item 32: classify network failures explicitly so
        # outages (ERR_INTERNET_DISCONNECTED storms) are distinguishable
        # from slow renders in the logs.
        _msg = f"{type(exc).__name__}: {exc}"
        if "ERR_ABORTED" in _msg:
            # Chromium commonly aborts an in-flight search navigation when
            # the page is reused for the next job. This is a navigation
            # interruption, not evidence that the network is unavailable.
            print(
                "[search] CODE=NAVIGATION_INTERRUPTED "
                f"goto was aborted: {_msg}"
            )
            return False
        if any(
            token in _msg
            for token in (
                "ERR_INTERNET_DISCONNECTED",
                "ERR_NETWORK_CHANGED",
                "ERR_QUIC_PROTOCOL_ERROR",
                "ERR_NAME_NOT_RESOLVED",
                "ERR_CONNECTION_RESET",
                "ERR_CONNECTION_TIMED_OUT",
                "net::",
            )
        ):
            print(
                "[search] CODE=NETWORK_UNAVAILABLE "
                f"goto failed: {_msg}"
            )
            try:
                from apps.observability.code_stats import record as _record

                _record("NETWORK_UNAVAILABLE")
            except Exception:
                pass
            return False

        print(
            "[search] goto warning: "
            f"{type(exc).__name__}: {exc}"
        )

        # A timeout after "commit" does not necessarily mean
        # navigation failed. LinkedIn can keep network activity
        # alive for a long time.

        if not _is_linkedin_jobs_page(
            page
        ):

            return False

        print(
            "[search] Navigation committed; "
            "continuing despite timeout."
        )

    if rate_limiter and response is not None:
        status = getattr(response, "status", None)
        headers = getattr(response, "headers", {}) or {}
        retry_after = next(
            (
                value
                for key, value in headers.items()
                if str(key).lower() == "retry-after"
            ),
            None,
        )
        rate_limiter.record_response(status, retry_after)
        if status == 429:
            backoff_until = rate_limiter.stats().get("backoff_until") or 0
            raise SourceRateLimited(
                rate_limiter.source,
                max(0.0, float(backoff_until) - time.time()),
            )

    # Let React start rendering.
    try:
        page.wait_for_timeout(
            settle_ms
        )
    except Exception:
        pass

    return _is_linkedin_jobs_page(
        page
    )


# ============================================================
# Wait for results
# ============================================================


def _results_count(
    page: Page,
) -> int:
    """Number of rendered results: job cards preferred, links fallback."""
    try:
        cards = page.locator(JOB_CARD_SELECTOR).count()
        if cards:
            return cards
    except Exception:
        pass
    try:
        components = page.locator(COMPONENT_CARD_SELECTOR).count()
        if components:
            return components
    except Exception:
        pass
    try:
        return page.locator(JOB_LINK_SELECTOR).count()
    except Exception:
        return 0


def _wait_for_search_results(
    page: Page,
    *,
    timeout_ms: int = 12_000,
) -> bool:
    """
    Wait until LinkedIn has rendered the search results.

    We wait for job-card containers first (the two-pane list) and
    fall back to direct job links (/jobs/view/<id> or
    ?currentJobId=<id>; detail pane / current DOM).
    Performs small scrolls to trigger lazy-loading if results
    aren't appearing yet.
    """

    deadline = (
        time.monotonic()
        + timeout_ms / 1000
    )

    last_count = 0
    scroll_attempts = 0
    max_scroll_attempts = 3

    while time.monotonic() < deadline:

        try:

            count = _results_count(page)

            if count > 0:

                print(
                    "[search] Job results detected: "
                    f"{count}"
                )

                return True

            if count != last_count:
                last_count = count

        except Exception:
            pass

        # Check for genuine "no results" empty state
        # (only if we've waited a bit and still nothing)
        if time.monotonic() > deadline - 3.0 and last_count == 0:
            try:
                no_results = page.locator(
                    "text=/no matching jobs|no results|0 results|no jobs found/i"
                )
                if no_results.count() > 0 and no_results.first.is_visible():
                    print(
                        "[search] Empty results state detected."
                    )
                    return False
            except Exception:
                pass

        # Trigger lazy-load with small scrolls if still no results
        if last_count == 0 and scroll_attempts < max_scroll_attempts:
            try:
                page.mouse.wheel(0, 800)
                page.wait_for_timeout(500)
                scroll_attempts += 1
                print(
                    f"[search] Scroll attempt {scroll_attempts} to trigger lazy-load"
                )
                continue
            except Exception:
                pass

        try:
            page.wait_for_timeout(
                300
            )
        except Exception:
            break

    print(
        "[search] CODE=SEARCH_TIMEOUT Timeout waiting for job links."
    )
    try:
        from apps.observability.code_stats import record as _record

        _record("SEARCH_TIMEOUT")
    except Exception:
        pass
    return False


# ============================================================
# Restore search page
# ============================================================


def _restore_search_page(
    page: Page,
    search_url: str,
    page_number: int,
    rate_limiter: SourceRateLimiter | None = None,
) -> bool:
    """
    Restore the search page after processing a job.

    We use the same robust navigation path as initial search.
    """

    if not _goto_search(
        page,
        search_url,
        timeout_ms=30_000,
        settle_ms=1_000,
        rate_limiter=rate_limiter,
    ):
        return False

    if not _wait_for_search_results(
        page,
        timeout_ms=12_000,
    ):
        return False

    # Recreate the approximate scroll position.
    # We intentionally do not require the exact previous DOM.
    if page_number > 1:

        for _ in range(
            page_number - 1
        ):

            try:

                page.mouse.wheel(
                    0,
                    1800,
                )

                page.wait_for_timeout(
                    700
                )

            except Exception:
                return False

    return True


# ============================================================
# Scroll verification
# ============================================================


def _find_results_scroll_container(
    page: Page,
):
    """Locate the inner scrollable job-list container.

    LinkedIn's two-pane search scrolls an inner div (overflow-y: auto),
    NOT the main viewport — page-level mouse.wheel() alone rarely
    triggers lazy-loading. Returns None when no job card is present.
    """
    try:
        return page.evaluate(
            """() => {
              const card = document.querySelector(
                "div.job-card-container[data-job-id]"
              ) || document.querySelector(
                "a[href*='currentJobId='],a[href*='/jobs/view/']"
              );
              if (!card) return null;
              let el = card.parentElement;
              for (let i = 0; i < 12 && el; i++) {
                const st = getComputedStyle(el);
                if ((st.overflowY === "auto" || st.overflowY === "scroll")
                    && el.scrollHeight > el.clientHeight + 50) {
                  // Mark it so Playwright can find it again.
                  el.setAttribute("data-ja-scroll", "1");
                  return {
                    scrollTop: el.scrollTop,
                    scrollHeight: el.scrollHeight,
                    clientHeight: el.clientHeight,
                  };
                }
                el = el.parentElement;
              }
              return null;
            }"""
        )
    except Exception:
        return None


def _scroll_results_once(
    page: Page,
    *,
    pixels: int = 1800,
) -> dict:
    """Scroll the results container once and verify movement.

    Returns {"scrolled": bool, "scroll_top": int|None,
             "scroll_height": int|None}.
    """
    before = _find_results_scroll_container(page)
    try:
        container = page.locator("[data-ja-scroll='1']").first
        if container.count():
            container.evaluate(
                f"el => el.scrollBy(0, {int(pixels)})"
            )
        else:
            page.mouse.wheel(0, pixels)
    except Exception:
        try:
            page.mouse.wheel(0, pixels)
        except Exception:
            return {"scrolled": False}
    try:
        page.wait_for_timeout(900)
    except Exception:
        pass
    after = _find_results_scroll_container(page)
    if before and after:
        moved = (after.get("scrollTop", 0) or 0) > (
            before.get("scrollTop", 0) or 0
        )
        grew = (after.get("scrollHeight", 0) or 0) > (
            before.get("scrollHeight", 0) or 0
        )
        return {
            "scrolled": bool(moved or grew),
            "scroll_top": after.get("scrollTop"),
            "scroll_height": after.get("scrollHeight"),
        }
    return {"scrolled": True}


def _collect_ids(
    page: Page,
) -> set[str]:
    """All job ids currently rendered (cards + bare links)."""
    ids: set[str] = set()
    ids.update(card["job_id"] for card in _extract_component_cards(page))
    try:
        cards = page.locator(JOB_CARD_SELECTOR)
        for index in range(cards.count()):
            try:
                job_id = (
                    cards.nth(index).get_attribute("data-job-id") or ""
                ).strip()
                if job_id.isdigit():
                    ids.add(job_id)
            except Exception:
                continue
    except Exception:
        pass
    try:
        for link in _extract_job_links(page):
            job_id = _job_id_from_href(link.get("href", ""))
            if job_id:
                ids.add(job_id)
    except Exception:
        pass
    return ids


# ============================================================
# Search telemetry
# ============================================================


@dataclass
class QueryTelemetry:
    keyword: str
    location: str = ""
    raw: int = 0
    new: int = 0
    duplicates: int = 0
    unique_companies: int = 0
    easy_apply: int = 0
    rejected_non_remote: int = 0
    capped_by_company: int = 0


def _log_telemetry(
    tel: QueryTelemetry,
) -> None:
    print(
        "[search-telemetry] "
        f"query={tel.keyword!r} "
        f"location={tel.location!r} "
        f"raw={tel.raw} new={tel.new} "
        f"duplicates={tel.duplicates} "
        f"companies={tel.unique_companies} "
        f"easy_apply={tel.easy_apply} "
        f"rejected_non_remote={tel.rejected_non_remote} "
        f"capped_by_company={tel.capped_by_company}"
    )


# ============================================================
# Main job streamer
# ============================================================


def _company_key(
    company: str,
) -> str:
    """Normalised company identity for diversity tracking."""
    return re.sub(r"\s+", " ", (company or "").strip().lower())


def _accept_candidate(
    job: JobCard,
    *,
    min_salary: float,
    remote_only: bool,
    max_jobs_per_company: int | None,
    company_counts: dict[str, int],
    seen: set[str],
    tel: QueryTelemetry,
) -> bool:
    """Apply dedup / salary / remote / company-cap filters."""

    if job.job_id in seen:
        tel.duplicates += 1
        return False

    if (
        min_salary
        and job.parsed_salary is not None
        and job.parsed_salary < min_salary
    ):
        return False

    # Apply remote filtering only when enabled in Django Admin.
    if remote_only:
        job.location = job.location or "Remote"

        try:
            check_job_remote(
                title=job.title,
                location=job.location,
                source="linkedin",
                enabled=remote_only,
            )
        except Exception as rejection:
            tel.rejected_non_remote += 1
            print(f"[search] rejected: {rejection}")
            return False

    key = _company_key(job.company)

    if (
        key
        and max_jobs_per_company
        and company_counts.get(key, 0) >= max_jobs_per_company
    ):
        tel.capped_by_company += 1
        print(
            f"[search] capped by company: "
            f"{job.company} | {job.title[:80]}"
        )
        return False

    seen.add(job.job_id)

    if key:
        company_counts[key] = company_counts.get(key, 0) + 1

    if job.list_easy_apply:
        tel.easy_apply += 1

    return True



def _collect_candidates(
    page: Page,
    keyword: str,
) -> list[JobCard]:
    """Extract every candidate JobCard currently rendered.

    Job-card containers first (title/company/location), then bare
    job links (/jobs/view/<id> or ?currentJobId=<id>) as a fallback
    for ids the cards missed.
    """
    candidates: list[JobCard] = []
    found_ids: set[str] = set()

    for raw_card in _extract_job_cards(page):
        job = _card_to_job(raw_card, keyword)
        if job is None:
            continue
        if job.job_id in found_ids:
            continue
        found_ids.add(job.job_id)
        candidates.append(job)

    for link in _best_link_per_job(_extract_job_links(page)):
        if _job_id_from_href(link.get("href", "")) in found_ids:
            continue
        job = _parse_search_link(link, keyword)
        if job is None:
            continue
        if job.job_id in found_ids:
            continue
        found_ids.add(job.job_id)
        candidates.append(job)

    return candidates

def stream_jobs(
    page: Page,
    keywords: list[str],
    location: str,
    job_types: list[str],
    min_salary: float,
    easy_apply_only: bool = True,
    max_pages_per_keyword: int = 1,
    remote_only: bool = True,
    experience_levels: list[str] | None = None,
    date_posted: str | None = None,
    workplace_types: list[str] | None = None,
    industries: list[str] | None = None,
    max_jobs_per_company: int | None = None,
    max_jobs_to_discover: int | None = None,
    keyword_scheduler: "KeywordScheduler | None" = None,
    locations: list[str] | None = None,
    max_search_combinations_per_run: int | None = 40,
    rate_limiter: SourceRateLimiter | None = None,
    enrich_details: bool = False,
) -> Iterator[JobCard]:

    seen: set[str] = set()
    company_counts: dict[str, int] = {}
    discovered_total = 0

    if keyword_scheduler is None:
        keyword_scheduler = KeywordScheduler()

    search_locations = list(
        dict.fromkeys(
            value.strip()
            for value in (locations or [location])
            if isinstance(value, str) and value.strip()
        )
    ) or [location]
    query_pairs = {
        f"{keyword}\u241f{search_location}": (keyword, search_location)
        for search_location in search_locations
        for keyword in keywords
    }
    remaining_queries = list(query_pairs)

    # Cycle the keyword list instead of running it once. A single pass
    # exhausts every keyword in a few hundred jobs, which ends the
    # generator and silently stops a long batch well before its attempt
    # cap. Re-running keywords surfaces fresh postings (LinkedIn results
    # churn) and keeps a high-volume run fed until max_jobs_to_discover
    # or the caller's own limit stops it. `seen` still dedupes within
    # the run, and the caller's applied-tracking skips job_ids already
    # recorded in previous runs.
    #
    # Stops after MAX_BARREN_KEYWORDS consecutive keywords that yield
    # nothing new, so a saturated keyword set terminates instead of
    # looping forever.
    MAX_BARREN_KEYWORDS = 15
    barren_keywords = 0
    pass_number = 0
    combinations_processed = 0
    combination_cap = (
        max_search_combinations_per_run
        if max_search_combinations_per_run
        and max_search_combinations_per_run > 0
        else None
    )

    while remaining_queries or (
        barren_keywords < MAX_BARREN_KEYWORDS
        and (
            max_jobs_to_discover is None
            or discovered_total < max_jobs_to_discover
        )
        and (
            combination_cap is None
            or combinations_processed < combination_cap
        )
    ):
        if combination_cap is not None and combinations_processed >= combination_cap:
            print(
                "[search] Search-combination cap reached: "
                f"{combinations_processed}/{combination_cap}"
            )
            return

        if not remaining_queries:
            pass_number += 1
            print(
                f"[search] Search-combination pool exhausted; "
                f"starting discovery pass {pass_number} "
                f"(discovered so far: {discovered_total})"
            )
            remaining_queries = list(query_pairs)
            if not remaining_queries:
                return

        pass_start_discovered = discovered_total

        query_key = keyword_scheduler.select_next_keyword(remaining_queries)
        remaining_queries.remove(query_key)
        keyword, search_location = query_pairs[query_key]
        combinations_processed += 1

        tel = QueryTelemetry(keyword=keyword, location=search_location)
        empty_pages_in_a_row = 0

        new_jobs_this_keyword = 0
        duplicate_jobs_this_keyword = 0

        print(f"\n[search] {keyword} × {search_location}")

        for page_number in range(
            1,
            max_pages_per_keyword + 1,
        ):
            if (
                max_jobs_to_discover
                and discovered_total >= max_jobs_to_discover
            ):
                print(
                    "[search] Discovery cap reached: "
                    f"{discovered_total}"
                )
                _log_telemetry(tel)
                return

            start = (page_number - 1) * PAGE_SIZE

            search_url = build_search_url(
                keyword,
                search_location,
                job_types,
                easy_apply_only,
                min_salary=min_salary,
                experience_levels=experience_levels,
                date_posted=date_posted,
                workplace_types=workplace_types,
                industries=industries,
                start=start,
                remote_only=remote_only,
            )

            print(f"[search] URL: {search_url}")

            max_attempts = 3
            attempt = 0
            navigation_ok = False
            genuine_empty_results = False

            while attempt < max_attempts and not navigation_ok:
                attempt += 1

                if attempt > 1:
                    # Phase 5 item 31: bounded retries with backoff
                    # (immediate retries hammered LinkedIn during
                    # outages — 120 timeouts in a single run).
                    _backoff_ms = 1000 * attempt
                    print(
                        f"[search] Retry {attempt}/{max_attempts} "
                        f"for keyword '{keyword}' page {page_number} "
                        f"after {_backoff_ms}ms backoff"
                    )
                    try:
                        page.wait_for_timeout(_backoff_ms)
                    except Exception:
                        pass

                if not _goto_search(
                    page,
                    search_url,
                    rate_limiter=rate_limiter,
                ):
                    print("[search] navigation failed.")
                    continue

                if _wait_for_search_results(page):
                    navigation_ok = True
                    break

                try:
                    no_results = page.locator(
                        "text=/no matching jobs|no results|0 results|no jobs found/i"
                    )

                    genuine_empty_results = (
                        no_results.count() > 0
                        and no_results.first.is_visible()
                    )
                except Exception:
                    genuine_empty_results = False

                if genuine_empty_results:
                    print(
                        f"[search] LinkedIn returned an empty result set "
                        f"for keyword '{keyword}' page {page_number}; "
                        "stopping pagination for this keyword."
                    )
                    break

                print(
                    f"[search] Wait for results failed "
                    f"(attempt {attempt}/{max_attempts})"
                )

            if genuine_empty_results:
                break

            if not navigation_ok:
                print(
                    f"[search] No job results rendered for keyword "
                    f"'{keyword}' page {page_number} after "
                    f"{max_attempts} attempts."
                )

                empty_pages_in_a_row += 1

                if empty_pages_in_a_row >= 2:
                    break

                continue

            print(
                f"[search] reading page "
                f"{page_number} (start={start})"
            )

            candidates = _collect_candidates(
                page,
                keyword,
            )

            tel.raw += len(candidates)

            jobs: list[JobCard] = []

            for job in candidates:
                if _accept_candidate(
                    job,
                    min_salary=min_salary,
                    remote_only=remote_only,
                    max_jobs_per_company=max_jobs_per_company,
                    company_counts=company_counts,
                    seen=seen,
                    tel=tel,
                ):
                    jobs.append(job)

            tel.new += len(jobs)
            tel.unique_companies = len(company_counts)

            jobs.sort(
                key=lambda job: (
                    not job.list_easy_apply,
                    _company_key(job.company),
                    job.title.lower(),
                )
            )

            print(
                f"[search] {keyword} "
                f"page {page_number}: "
                f"{len(jobs)} new job(s)"
            )

            if not jobs:
                empty_pages_in_a_row += 1

                if empty_pages_in_a_row >= 2:
                    print(
                        "[search] Two consecutive empty pages; "
                        "moving to next keyword."
                    )
                    break
            else:
                empty_pages_in_a_row = 0

            restore_failed = False

            for job in jobs:
                discovered_total += 1

                if enrich_details:
                    job = enrich_job_card(
                        page,
                        job,
                        restore_url=search_url,
                        rate_limiter=rate_limiter,
                    )

                print(
                    f"[job] {job.title[:100]}"
                    f" @ {job.company[:60]}"
                    f" | id={job.job_id}"
                )

                yield job

                if (
                    max_jobs_to_discover
                    and discovered_total >= max_jobs_to_discover
                ):
                    print(
                        "[search] Discovery cap reached: "
                        f"{discovered_total}"
                    )
                    _log_telemetry(tel)
                    return

                restored = _restore_search_page(
                    page,
                    search_url,
                    page_number,
                    rate_limiter=rate_limiter,
                )

                if not restored:
                    print(
                        "[search] Could not restore "
                        "search page; moving to next keyword "
                        "with a fresh navigation."
                    )
                    restore_failed = True
                    break

            if restore_failed:
                break

            # Keep the existing bounded lazy-loading behaviour.
            for scroll_round in range(3):
                before_ids = set(seen)
                revealed: set[str] = set()

                for scroll_iter in range(8):
                    movement = _scroll_results_once(page)

                    if not movement.get("scrolled", True):
                        print(
                            f"[search] Scroll {scroll_iter + 1}: "
                            "container did not move; "
                            "scroll mechanism exhausted."
                        )
                        break

                    after_ids = _collect_ids(page)

                    revealed = (
                        after_ids
                        - seen
                        - before_ids
                    )

                    if revealed:
                        print(
                            f"[search] Scroll {scroll_iter + 1}: "
                            f"found {len(revealed)} new job(s)"
                        )
                        break

                    print(
                        f"[search] Scroll {scroll_iter + 1}: "
                        "no new jobs"
                    )

                if not revealed:
                    if scroll_round == 0:
                        print("[search] No new jobs after scroll.")
                    break

                extra: list[JobCard] = []

                round_candidates = _collect_candidates(
                    page,
                    keyword,
                )

                tel.raw += len(round_candidates)

                for job in round_candidates:
                    if job.job_id not in revealed:
                        continue

                    if _accept_candidate(
                        job,
                        min_salary=min_salary,
                        remote_only=remote_only,
                        max_jobs_per_company=max_jobs_per_company,
                        company_counts=company_counts,
                        seen=seen,
                        tel=tel,
                    ):
                        extra.append(job)

                if not extra:
                    break

                extra.sort(
                    key=lambda job: (
                        not job.list_easy_apply,
                        _company_key(job.company),
                        job.title.lower(),
                    )
                )

                for job in extra:
                    discovered_total += 1

                    if enrich_details:
                        job = enrich_job_card(
                            page,
                            job,
                            restore_url=search_url,
                            rate_limiter=rate_limiter,
                        )

                    print(
                        f"[job] {job.title[:100]}"
                        f" @ {job.company[:60]}"
                        f" | id={job.job_id}"
                    )

                    yield job

                    if (
                        max_jobs_to_discover
                        and discovered_total >= max_jobs_to_discover
                    ):
                        print(
                            "[search] Discovery cap reached: "
                            f"{discovered_total}"
                        )
                        _log_telemetry(tel)
                        return

                    restored = _restore_search_page(
                        page,
                        search_url,
                        page_number,
                        rate_limiter=rate_limiter,
                    )

                    if not restored:
                        break

            # End of page.

        _log_telemetry(tel)

        new_jobs_this_keyword = tel.new
        duplicate_jobs_this_keyword = tel.duplicates

        keyword_scheduler.record_keyword_result(
            query_key,
            new_jobs_this_keyword,
            duplicate_jobs_this_keyword,
        )

        # A keyword that produced nothing new counts toward the barren
        # budget; any new job resets it. This is what eventually stops
        # discovery against a saturated keyword set.
        if discovered_total == pass_start_discovered:
            barren_keywords += 1
        else:
            barren_keywords = 0
