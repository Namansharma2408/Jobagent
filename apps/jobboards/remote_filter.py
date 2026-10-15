from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


CONFIG_PATH = Path("config/search_config.json")


# ============================================================
# Patterns
# ============================================================

# Text that indicates a job CAN be done remotely.
# ("remotely"/"everywhere" cover Wellfound's own taxonomy:
# "Hires remotely: Everywhere", "Remote (Everywhere)".)
REMOTE_POSITIVE = re.compile(
    r"\b("
    r"remote(ly)?"
    r"|work\s+from\s+home"
    r"|wfh"
    r"|work\s+from\s+anywhere"
    r"|worldwide"
    r"|everywhere"
    r"|distributed"
    r"|fully\s+distributed"
    r"|100%\s+remote"
    r"|remote\s+(?:first|friendly)"
    r")\b",
    re.IGNORECASE,
)

# Text that indicates the job REQUIRES being at a physical
# location (office / city), i.e. NOT remote.
ONSITE_REQUIRED = re.compile(
    r"\b("
    r"on[\s-]?site"
    r"|in[\s-]?office"
    r"|from\s+(?:our|the)\s+office"
    r"|office\s+based"
    r"|work\s+from\s+office"
    r"|wfo"
    r"|hybrid"
    r"|relocat(?:e|ion)"
    r")\b",
    re.IGNORECASE,
)

# Application QUESTIONS that DEMAND presence at a specific
# physical location. These are strong onsite signals: the
# ROLE requires the candidate to be somewhere concrete, so
# under remote-only mode the application is rejected.
ONSITE_DEMAND_QUESTION = re.compile(
    r"("
    r"must\s+(?:be\s+)?(?:work|working)\s+from"
    r"|have\s+to\s+work\s+from"
    r"|need\s+to\s+work\s+from"
    r"|required\s+to\s+work\s+from"
    r"|will\s+work\s+from"
    r"|must\s+be\s+(?:based|present|on[\s-]?site)"
    r"|will\s+be\s+(?:based|present|working|on[\s-]?site)"
    r"|you\s+will\s+be\s+(?:based|working)"
    r"|required\s+to\s+(?:be\s+(?:at|in|present)|commute|relocat)"
    r"|work\s+from\s+(?:our|the)\b[^.?!]*\boffice\b"
    r"|based\s+(?:out\s+of|in|at)\s+(?:our|the)\b[^.?!]*\boffice\b"
    r"|requires?\s+daily\s+(?:presence|attendance)"
    r"|daily\s+(?:presence|attendance)"
    r"|presence\s+(?:at|in)\s+(?:the|our|an?\s+)?office"
    r"|come\s+to\s+(?:the\s+)?office"
    r"|commut(?:e|ing)\s+to\s+(?:the|our|an?\s+)?\s*office"
    r"|available\s+for\s+(?:this\s+)?location"
    r"|available\s+to\s+work\s+from"
    r"|are\s+you\s+located\s+in"
    r"|on[\s-]?site"
    r")",
    re.IGNORECASE,
)

# Application QUESTIONS that merely ask about the CANDIDATE'S
# preferences (relocation willingness, preferred work mode,
# comfort with commuting, ...). They say nothing about where
# the JOB must be done, so they NEVER reject under
# remote-only mode.
PREFERENCE_QUESTION = re.compile(
    r"("
    r"are\s+you\s+willing\s+to\s+relocat"
    r"|willing(?:ness)?\s+to\s+relocat"
    r"|open\s+to\s+relocat"
    r"|open\s+to\s+(?:working\s+(?:on[\s-]?site|from\s+(?:the\s+)?office|hybrid|remotely)|hybrid|on[\s-]?site)"
    r"|comfortable\s+(?:with\s+)?(?:commut|relocat|working\s+(?:from\s+(?:the\s+)?office|on[\s-]?site|hybrid|remotely))"
    r"|willing(?:ness)?\s+to\s+(?:commute|work\s+from\s+(?:the\s+)?office|work\s+on[\s-]?site|be\s+on[\s-]?site)"
    r"|able\s+to\s+commut"
    r"|commut(?:e|ing)\s+to\b"
    r"|preferred\s+(?:work\s+)?(?:location|mode|arrangement|environment|model|city|office)"
    r"|work\s+(?:mode|location|arrangement)\s+preference"
    r"|preference\s+(?:of|for|between)\b"
    r"|(?:remote|hybrid|on[\s-]?site|wfo|work\s+from\s+(?:the\s+)?office)[^\n]{0,30}\bpreference"
    r"|(?:remote|hybrid|on[\s-]?site|wfo|work\s+from\s+office)\s*[/|,]\s*(?:hybrid|remote|on[\s-]?site|wfo|work\s+from\s+office)"
    r"|work\s+from\s+office"
    r")",
    re.IGNORECASE,
)

_REMOTE_REGIONS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Worldwide", re.compile(r"\b(worldwide|global|anywhere in the world)\b", re.I)),
    ("India", re.compile(r"\b(india|indian time zone|india only)\b", re.I)),
    ("United States", re.compile(r"\b(united states|u\.s\.|usa|us|us only|us-based)\b", re.I)),
    ("Canada", re.compile(r"\b(canada|canadian time zone|canada only)\b", re.I)),
    ("United Kingdom", re.compile(r"\b(united kingdom|uk only|uk-based|great britain)\b", re.I)),
    ("Europe", re.compile(r"\b(europe|european union|eu only)\b", re.I)),
    ("EMEA", re.compile(r"\bemea\b", re.I)),
    ("APAC", re.compile(r"\b(apac|asia[ -]?pacific)\b", re.I)),
    ("Australia", re.compile(r"\b(australia|australian time zone)\b", re.I)),
    ("Singapore", re.compile(r"\b(singapore|singapore only)\b", re.I)),
    ("Japan", re.compile(r"\b(japan)\b", re.I)),
    ("South Korea", re.compile(r"\b(south korea|korea)\b", re.I)),
    ("New Zealand", re.compile(r"\b(new zealand)\b", re.I)),
)

_COUNTRY_ALIASES = {
    "india": {"india"},
    "united states": {"united states", "usa", "us"},
    "canada": {"canada"},
    "united kingdom": {"united kingdom", "uk", "great britain"},
    "australia": {"australia"},
    "singapore": {"singapore"},
    "germany": {"germany"},
    "netherlands": {"netherlands"},
    "ireland": {"ireland"},
    "france": {"france"},
    "switzerland": {"switzerland"},
    "sweden": {"sweden"},
    "norway": {"norway"},
    "denmark": {"denmark"},
    "finland": {"finland"},
    "japan": {"japan"},
    "south korea": {"south korea", "korea"},
    "new zealand": {"new zealand"},
}


class RemoteOnlyRejection(RuntimeError):
    """Raised when a job or question violates remote-only policy."""


def extract_remote_region(title: str = "", location: str = "") -> tuple[bool, str]:
    """Return explicit remote status and a region only when the listing says one.

    A bare "Remote" label remains region="unspecified"; it is never treated
    as worldwide eligibility.
    """
    remote = is_remote_text(f"{title or ''} {location or ''}")
    if not remote:
        return False, ""

    # A workplace signal in the listing location is strongest. The title is
    # only consulted for explicit geography when the location is incomplete.
    text = f"{location or ''} {title or ''}"
    for region, pattern in _REMOTE_REGIONS:
        if pattern.search(text):
            return True, region
    return True, "unspecified"


def authorized_work_countries(profile: dict[str, Any] | None) -> set[str]:
    """Read only explicit country-specific work-authorization facts."""
    if not isinstance(profile, dict):
        return set()

    explicit_status: dict[str, bool] = {}
    country_fact = (
        profile.get("application_preferences", {}).get(
            "work_authorization_country"
        )
        if isinstance(profile.get("application_preferences"), dict)
        else None
    )
    def visit(value: Any) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                match = re.fullmatch(r"work_authorized_in_(.+)", str(key), re.I)
                if match and isinstance(item, bool):
                    country = match.group(1).replace("_", " ").casefold()
                    explicit_status[country] = item
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)

    visit(profile)
    authorized = {
        country for country, allowed in explicit_status.items() if allowed
    }
    if isinstance(country_fact, str) and country_fact.strip():
        preferred_country = country_fact.strip().casefold()
        if explicit_status.get(preferred_country) is not False:
            authorized.add(preferred_country)
    return authorized


def remote_region_is_eligible(
    remote_region: str,
    authorized_countries: set[str],
) -> bool:
    """Require a known region compatible with explicit authorization facts."""
    region = (remote_region or "").strip().casefold()
    countries = {value.strip().casefold() for value in authorized_countries if value}
    if region in {"worldwide", "global"}:
        return True
    if region == "apac":
        return bool(
            countries
            & {
                "india", "singapore", "australia", "japan",
                "south korea", "new zealand",
            }
        )
    if region == "europe":
        return bool(
            countries
            & {
                "united kingdom", "uk", "ireland", "france", "germany",
                "netherlands", "switzerland", "sweden", "norway",
                "denmark", "finland", "spain", "italy",
            }
        )
    if region == "emea":
        return bool(
            countries
            & {
                "united kingdom", "uk", "ireland", "france", "germany",
                "netherlands", "switzerland", "sweden", "norway",
                "denmark", "finland", "spain", "italy", "south africa",
                "united arab emirates", "uae",
            }
        )
    aliases = _COUNTRY_ALIASES.get(region, {region})
    normalized_aliases = aliases | {
        "united states of america" if region == "united states" else region
    }
    return bool(countries & normalized_aliases)


# ============================================================
# Config
# ============================================================

@lru_cache(maxsize=1)
def remote_only_enabled(
    config_path: Path | str = CONFIG_PATH,
) -> bool:

    try:

        config = json.loads(
            Path(config_path).read_text(
                encoding="utf-8",
            )
        )

        return bool(
            config.get(
                "remote_only",
                True,
            )
        )

    except Exception:

        # Fail safe: without explicit config, keep the
        # remote-only policy ON.
        return True


def disable_for_tests() -> None:
    remote_only_enabled.cache_clear()


# ============================================================
# Job-level checks
# ============================================================

def is_remote_text(text: str) -> bool:

    if not text:
        return False

    return bool(
        REMOTE_POSITIVE.search(text)
    )


def is_onsite_text(text: str) -> bool:

    if not text:
        return False

    return bool(
        ONSITE_REQUIRED.search(text)
    )


def is_remote_job(
    title: str,
    location: str = "",
    description: str = "",
) -> bool:
    """
    Decide whether a job posting satisfies the
    remote-only policy.

    Rules:

        1. Anything explicitly onsite/hybrid/relocation
           is ALWAYS rejected, even if it also mentions
           remote.
        2. Otherwise the job must carry an explicit
           remote signal in its title or location.
        3. A description alone can confirm remote only
           when no contradicting onsite signal exists
           and no concrete office location is given.
    """

    haystack_title = f"{title or ''} {location or ''}"

    if is_onsite_text(haystack_title):
        return False

    if is_remote_text(haystack_title):
        return True

    if description:

        desc = description

        if is_onsite_text(desc):
            return False

        if is_remote_text(desc):
            return True

    return False


def check_job_remote(
    title: str,
    location: str = "",
    description: str = "",
    source: str = "",
    enabled: bool | None = None,
) -> None:
    """
    Gatekeeper for job postings.

    Raises RemoteOnlyRejection when remote-only mode is
    enabled and the job is not verifiably remote.
    """

    if enabled is None:
        enabled = remote_only_enabled()
    if not enabled:
        return

    if is_remote_job(
        title=title,
        location=location,
        description=description,
    ):
        return

    raise RemoteOnlyRejection(
        "Remote-only mode: rejecting "
        f"{source or 'job'} "
        f"{title!r} "
        f"(location={location or 'unknown'!r}) "
        "because no remote signal was found."
    )


# ============================================================
# Question-level checks
# ============================================================

def is_onsite_demand_question(
    question: str,
) -> bool:

    if not question:
        return False

    return bool(
        ONSITE_DEMAND_QUESTION.search(question)
    )


def is_preference_question(
    question: str,
) -> bool:

    if not question:
        return False

    return bool(
        PREFERENCE_QUESTION.search(question)
    )


def is_location_question(question: str) -> bool:
    """
    Broad detector: is this question about location /
    work-mode at all, either as a demand on the candidate
    or as a preference question?
    """

    if not question:
        return False

    if is_onsite_demand_question(question):
        return True

    return is_preference_question(question)


def check_question_remote(
    question: str,
) -> None:
    """
    Gatekeeper for individual form questions.

    Two tiers:

        1. Strong onsite-demand phrasings ("must work from
           our Bangalore office", "onsite only in Berlin",
           "requires daily presence at office", "you will
           be based in our London office") reject the
           application.
        2. Candidate-preference phrasings ("Are you willing
           to relocate?", "open to relocation", "preferred
           work location", "work from office / hybrid /
           remote preference", "are you comfortable
           commuting") describe the candidate, not the
           job, so they NEVER reject.
    """

    if not remote_only_enabled():
        return

    # Tier 1: strong demand phrases always win, even when
    # the question also contains preference wording.
    if is_onsite_demand_question(question):
        raise RemoteOnlyRejection(
            "Remote-only mode: rejecting application. "
            "Question demands presence at a specific "
            f"physical location: {question!r}"
        )

    # Tier 2: preference phrasings (and anything that is
    # not a strong demand) are skipped.
    return
