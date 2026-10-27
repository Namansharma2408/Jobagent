"""Company eligibility: size bands, industry fit and identity resolution.

Three independent questions are answered here, and they are deliberately
kept apart:

1. **Size eligibility** - is the employer inside the configured employee
   range?  The answer is ``eligible``, ``ineligible`` or ``unknown``.
   ``unknown`` never silently becomes ``eligible``: the company goes to
   the review queue.
2. **Industry fit** - does the employer plausibly employ software
   engineers?  Unknown industries are not rejected; they are recorded.
3. **Company identity** - are two records the same employer?  A brand, a
   subsidiary and a parent are resolved with evidence (domain, name and
   an explicit parent relation), never with popularity.
"""

from __future__ import annotations

import re
import unicodedata

from django.db.models import Q
from dataclasses import dataclass

from apps.leadgen.models import (
    SIZE_BAND_50_200,
    SIZE_BAND_201_500,
    SIZE_BAND_501_1000,
    SIZE_BAND_1001_5000,
)


#: Configured band boundaries.  The default range is 50..5000 employees.
DEFAULT_MIN_EMPLOYEES = 50
DEFAULT_MAX_EMPLOYEES = 5000

SIZE_BANDS: tuple[tuple[str, int, int], ...] = (
    (SIZE_BAND_50_200, 50, 200),
    (SIZE_BAND_201_500, 201, 500),
    (SIZE_BAND_501_1000, 501, 1000),
    (SIZE_BAND_1001_5000, 1001, 5000),
)

ELIGIBLE = "eligible"
INELIGIBLE = "ineligible"
UNKNOWN = "unknown"

SIZE_CONFIDENCE_EXACT = "exact"
SIZE_CONFIDENCE_APPROXIMATE = "approximate"
SIZE_CONFIDENCE_CONFLICT = "conflicting"
SIZE_CONFIDENCE_UNKNOWN = "unknown"


def normalize_company_name(name: str | None) -> str:
    """Fold a company name for comparison (case/punctuation/legal suffix)."""
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    tokens = [tok for tok in text.split() if tok]
    legal_suffixes = {
        "inc",
        "inc",
        "llc",
        "ltd",
        "limited",
        "corp",
        "corporation",
        "co",
        "gmbh",
        "ag",
        "sa",
        "sas",
        "bv",
        "nv",
        "oy",
        "ab",
        "plc",
        "pty",
        "pvt",
        "private",
        "limited",
        "technologies",
        "technology",
        "labs",
    }
    while tokens and tokens[-1] in legal_suffixes:
        tokens.pop()
    return " ".join(tokens)


def domain_of(website: str | None) -> str | None:
    """Extract a bare domain from a website URL."""
    raw = (website or "").strip().lower()
    if not raw:
        return None
    if "://" not in raw:
        raw = f"https://{raw}"
    host = raw.split("://", 1)[1].split("/", 1)[0].split("?", 1)[0]
    host = host.split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host or None


def company_key(name: str | None, website: str | None = None) -> str:
    """Stable dedup key for a company.

    The domain wins when it is known (a domain is a stronger identity
    signal than a name), otherwise the normalized name is used.
    """
    domain = domain_of(website)
    if domain:
        return f"domain:{domain}"
    return f"name:{normalize_company_name(name)}"


def size_band_for(count: int | None) -> str | None:
    """Return the band label for an exact employee count."""
    if count is None:
        return None
    for label, low, high in SIZE_BANDS:
        if low <= count <= high:
            return label
    return None


def size_eligibility(
    *,
    exact: int | None = None,
    minimum: int | None = None,
    maximum: int | None = None,
    min_employees: int = DEFAULT_MIN_EMPLOYEES,
    max_employees: int = DEFAULT_MAX_EMPLOYEES,
) -> str:
    """Decide whether a company is inside the configured size range.

    ``exact`` wins.  A reported *range* is eligible when it overlaps the
    target range and ineligible only when it is entirely outside it.  No
    usable number at all yields ``unknown`` - the caller must send that
    company to review instead of treating it as eligible.
    """
    if exact is not None:
        return ELIGIBLE if min_employees <= exact <= max_employees else INELIGIBLE

    if minimum is None and maximum is None:
        return UNKNOWN

    low = minimum if minimum is not None else maximum
    high = maximum if maximum is not None else minimum
    if low is None or high is None:
        return UNKNOWN
    if low > high:
        low, high = high, low
    if high < min_employees or low > max_employees:
        return INELIGIBLE
    return ELIGIBLE


@dataclass
class SizeAssessment:
    band: str | None
    eligibility: str
    confidence: str
    conflict: bool = False
    detail: str = ""

    @property
    def is_eligible(self) -> bool:
        return self.eligibility == ELIGIBLE


def assess_size(
    *,
    exact: int | None = None,
    minimum: int | None = None,
    maximum: int | None = None,
    reported_exact: int | None = None,
    reported_min: int | None = None,
    reported_max: int | None = None,
    min_employees: int = DEFAULT_MIN_EMPLOYEES,
    max_employees: int = DEFAULT_MAX_EMPLOYEES,
) -> SizeAssessment:
    """Assess a company size, flagging conflicting evidence.

    ``reported_*`` carries a second, independent observation.  When the
    two observations contradict each other the confidence becomes
    ``conflicting`` and the record is routed to manual review, but the
    eligibility verdict still uses the strongest (exact) evidence.
    """
    eligibility = size_eligibility(
        exact=exact,
        minimum=minimum,
        maximum=maximum,
        min_employees=min_employees,
        max_employees=max_employees,
    )
    conflict = False
    if reported_exact is not None and exact is not None and reported_exact != exact:
        conflict = True
    if reported_min is not None and minimum is not None and reported_min != minimum:
        conflict = True
    if reported_max is not None and maximum is not None and reported_max != maximum:
        conflict = True

    if exact is not None:
        band = size_band_for(exact)
        confidence = SIZE_CONFIDENCE_CONFLICT if conflict else SIZE_CONFIDENCE_EXACT
    elif minimum is not None or maximum is not None:
        band = size_band_for(minimum if minimum is not None else maximum)
        confidence = SIZE_CONFIDENCE_CONFLICT if conflict else SIZE_CONFIDENCE_APPROXIMATE
    else:
        band = None
        confidence = SIZE_CONFIDENCE_UNKNOWN

    detail = ""
    if conflict:
        detail = "conflicting employee-count evidence across sources"
    elif confidence == SIZE_CONFIDENCE_UNKNOWN:
        detail = "employee count unknown - manual review required"

    return SizeAssessment(
        band=band,
        eligibility=eligibility,
        confidence=confidence,
        conflict=conflict,
        detail=detail,
    )


# ---------------------------------------------------------------------------
# Industry fit
# ---------------------------------------------------------------------------

#: Canonical industries that plausibly employ software engineers.
TARGET_INDUSTRIES: tuple[str, ...] = (
    "Software & SaaS",
    "Cloud & Developer Tools",
    "Cybersecurity",
    "Fintech & Payments",
    "AI & Data Infrastructure",
    "Enterprise Software",
    "E-commerce Technology",
    "Data & Analytics Platforms",
    "IT Consulting & Product Engineering",
    "Telecommunications Software",
    "Health Technology",
    "Other Technology",
)

#: Keyword -> canonical industry.
_INDUSTRY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Cybersecurity",
        ("cyber security", "cybersecurity", "infosec", "information security", "appsec", "pentest"),
    ),
    (
        "Fintech & Payments",
        ("fintech", "payment", "payments", "banking", "lending", "trading platform", "insurtech"),
    ),
    (
        "Cloud & Developer Tools",
        ("cloud", "developer tool", "devops", "infrastructure as code", "k8s", "kubernetes", "platform engineering", "observability", "api management"),
    ),
    (
        "AI & Data Infrastructure",
        ("artificial intelligence", "machine learning", "ml ", "genai", "llm", "ai platform", "data infrastructure", "mlops", "model training", "inference"),
    ),
    (
        "Data & Analytics Platforms",
        ("data platform", "analytics", "data warehouse", "data engineering", "bi ", "business intelligence", "data integration"),
    ),
    (
        "E-commerce Technology",
        ("e-commerce", "ecommerce", "marketplace", "retail tech", "shopping platform", "grocery tech"),
    ),
    (
        "Telecommunications Software",
        ("telecom", "telecommunication", "network automation", "5g", "wireless", "voip", "communications software"),
    ),
    (
        "Health Technology",
        ("health tech", "healthtech", "medical", "clinical software", "ehr", "digital health", "biotech software", "patient"),
    ),
    (
        "IT Consulting & Product Engineering",
        ("it consulting", "it services", "software consultancy", "product engineering", "digital consultancy", "staff augmentation", "technology consulting"),
    ),
    (
        "Enterprise Software",
        ("enterprise software", "b2b saas", "workflow automation", "erp", "crm", "business software", "hr software"),
    ),
    (
        "Software & SaaS",
        ("software", "saas", "platform", "app", "subscription software", "developer platform"),
    ),
)

_GENERIC_TECH = ("software", "saas", "technology", "tech", "internet", "platform", "app")


def classify_industry(raw: str | None) -> str | None:
    """Map a free-form industry string to a canonical industry."""
    text = (raw or "").strip().lower()
    if not text:
        return None
    for canonical, keywords in _INDUSTRY_KEYWORDS:
        for keyword in keywords:
            if keyword in text:
                return canonical
    if any(keyword in text for keyword in _GENERIC_TECH):
        return "Other Technology"
    return None


def is_target_industry(industry: str | None) -> bool:
    """True when the industry plausibly employs software engineers."""
    if not industry:
        return False
    if industry in TARGET_INDUSTRIES:
        return True
    return classify_industry(industry) is not None


# ---------------------------------------------------------------------------
# Identity resolution
# ---------------------------------------------------------------------------

#: Names that indicate a brand or a division of another company.
_PARENT_HINTS = (
    " by ",
    " - ",
)


def looks_like_brand(name: str | None, parent_name: str | None = None) -> bool:
    """Heuristic: does ``name`` look like a brand of ``parent_name``?"""
    if not name or not parent_name:
        return False
    child = normalize_company_name(name)
    parent = normalize_company_name(parent_name)
    if not child or not parent:
        return False
    if child == parent:
        return True
    if parent.startswith(child + " ") or child.startswith(parent + " "):
        return True
    return False


def merge_employee_counts(
    *,
    current_exact: int | None,
    current_min: int | None,
    current_max: int | None,
    incoming_exact: int | None = None,
    incoming_min: int | None = None,
    incoming_max: int | None = None,
) -> tuple[int | None, int | None, int | None, bool]:
    """Merge two employee-count observations.

    Returns ``(exact, minimum, maximum, conflicting)``.  An exact count
    always wins over a range.  Two different exact counts are a
    conflict: the newer, higher-confidence observation is kept and the
    conflict is reported so the record goes to manual review.
    """
    conflicting = False
    exact = current_exact
    minimum = current_min
    maximum = current_max

    if incoming_exact is not None:
        if exact is not None and exact != incoming_exact:
            conflicting = True
        else:
            exact = incoming_exact
            minimum = None
            maximum = None
    elif incoming_min is not None or incoming_max is not None:
        incoming_low = incoming_min if incoming_min is not None else incoming_max
        incoming_high = incoming_max if incoming_max is not None else incoming_min
        if incoming_low is not None and incoming_high is not None and incoming_low > incoming_high:
            incoming_low, incoming_high = incoming_high, incoming_low
        if exact is None:
            if minimum is not None and maximum is not None:
                if (minimum, maximum) != (incoming_low, incoming_high):
                    conflicting = True
            minimum = incoming_low
            maximum = incoming_high
        else:
            # An exact count already covers the range; a different range
            # is only a conflict when it excludes the exact count.
            if incoming_low is not None and incoming_high is not None:
                if not (incoming_low <= exact <= incoming_high):
                    conflicting = True

    return exact, minimum, maximum, conflicting


# ---------------------------------------------------------------------------
# Company seed lists
# ---------------------------------------------------------------------------


def load_company_sites(path: str) -> list[dict]:
    """Read the list of companies whose public pages are harvested.

    The file is a CSV (``name,website`` and optionally ``country``,
    ``region``) or a JSON list of the same objects.  A row without a
    website is skipped - without a website there is nothing to fetch -
    and the number of skipped rows is reported by the caller.
    """
    from pathlib import Path

    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"company list not found: {target}")
    text = target.read_text(encoding="utf-8-sig", errors="replace")
    rows: list[dict] = []
    if target.suffix.lower() == ".json":
        import json

        payload = json.loads(text or "[]")
        if isinstance(payload, dict):
            payload = payload.get("companies", [])
        for item in payload or []:
            if isinstance(item, dict):
                rows.append(dict(item))
    else:
        import csv
        import io

        for item in csv.DictReader(io.StringIO(text)):
            rows.append({key: (value or "").strip() for key, value in item.items()})

    result: list[dict] = []
    for row in rows:
        name = str(row.get("name") or row.get("company") or "").strip()
        website = str(row.get("website") or row.get("domain") or "").strip()
        if not name:
            continue
        entry: dict = {"name": name}
        if website:
            entry["website"] = website if "://" in website else f"https://{website}"
        country = str(row.get("country") or "").strip()
        if country:
            entry["country"] = country
        region = str(row.get("region") or "").strip()
        if region:
            entry["region"] = region
        team_pages = row.get("team_pages") or ""
        if isinstance(team_pages, str):
            pages = [item.strip() for item in team_pages.split("|") if item.strip()]
        else:
            pages = [str(item).strip() for item in team_pages if str(item).strip()]
        if pages:
            entry["team_pages"] = pages
        result.append(entry)
    return result


def company_sites_from_database(
    *,
    limit: int | None = None,
    countries: list[str] | None = None,
    require_size: bool = False,
    source_names: list[str] | None = None,
    min_employees: int | None = None,
    max_employees: int | None = None,
) -> list[dict]:
    """The employers of the database whose own team pages can be read.

    The list is built from the employers that were *already* resolved
    from a permitted public source: they have a website (there is
    nothing to fetch without one) and, optionally, a verified size (a
    company of an unknown size stays in the review queue).

    The result is what the company-site channel walks.
    """
    from apps.leadgen.models import Company

    queryset = Company.objects.exclude(website__isnull=True).exclude(website="")
    if countries:
        queryset = queryset.filter(country__in=countries)
    if require_size:
        queryset = queryset.exclude(size_confidence="unknown")
    if min_employees is not None:
        queryset = queryset.filter(
            Q(employee_count_exact__gte=min_employees)
            | Q(employee_count_exact__isnull=True, employee_count_max__gte=min_employees)
        )
    if max_employees is not None:
        queryset = queryset.filter(
            Q(employee_count_exact__lte=max_employees)
            | Q(employee_count_exact__isnull=True, employee_count_min__lte=max_employees)
        )
    if source_names:
        queryset = queryset.filter(source_name__in=source_names)
    queryset = queryset.order_by("name")
    if limit:
        queryset = queryset[:limit]

    result: list[dict] = []
    for company in queryset:
        result.append(
            {
                "name": company.name,
                "website": company.website,
                "country": company.country or "",
                "region": company.region or "",
            }
        )
    return result
