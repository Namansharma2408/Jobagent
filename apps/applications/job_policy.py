"""Which jobs are worth applying to, decided before Easy Apply opens.

Deterministic rules from the operator's targeting answers (2026-11-29):

* **Level** — titles above the candidate's level (senior, staff, lead,
  principal, architect, manager, head, director, VP, chief) are skipped.
  "Member of Technical Staff" is a level-neutral title and is kept.
* **Experience asked** — up to ``max_years_required`` (5) is applied to;
  more is skipped.
* **Geography** — the home country (India) is always fine. Abroad, a job
  is kept only when it is remote and not restricted to local work
  authorisation, or when it is in a sponsor country and the posting
  offers visa sponsorship.
* **Language** — postings that require a language the candidate does not
  speak, or are not written in English, are skipped.
* **Terms** — unpaid, commission-only and pay-to-apply postings are
  skipped. Bonds, service agreements and shifts are acceptable.
* **Fit** — ``min_fit`` (0.5); jobs asking at most ``junior_years`` (2)
  years, or no years, need only ``min_fit_junior`` (0.4).

Settings live in ``config/automation.yaml`` under ``job_selection``.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_DEFAULTS: dict[str, Any] = {
    "enabled": True,
    "min_fit": 0.5,
    "min_fit_junior": 0.4,
    "junior_years": 2,
    "max_years_required": 5,
    "home_country": "India",
    "sponsor_countries": ["United States", "United Kingdom", "Canada", "Australia"],
    "spoken_languages": ["english", "hindi"],
}

_LEVEL_TITLE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|head|architect|manager|director|vp|vice president|chief)\b", re.I
)
_MTS = re.compile(r"member of (the )?technical staff", re.I)

_INDIA = re.compile(
    r"\b(india|bharat|bengaluru|bangalore|hyderabad|pune|mumbai|navi mumbai|thane|delhi|new delhi|ncr|gurugram"
    r"|gurgaon|noida|greater noida|faridabad|ghaziabad|chennai|kolkata|ahmedabad|gandhinagar|jaipur|kochi|cochin"
    r"|thiruvananthapuram|trivandrum|coimbatore|indore|bhopal|chandigarh|mohali|lucknow|nagpur|surat|vadodara"
    r"|visakhapatnam|vizag|bhubaneswar|mysuru|mysore|mangaluru|mangalore|karnataka|maharashtra|telangana"
    r"|tamil nadu|kerala|gujarat|haryana|uttar pradesh|west bengal|rajasthan|odisha|punjab)\b", re.I
)
_COUNTRIES: dict[str, re.Pattern[str]] = {
    "United States": re.compile(
        r"\b(united states|usa|u\.s\.a?\.?|us|america|san francisco|new york|nyc|seattle|austin|boston|chicago"
        r"|los angeles|bay area|california|texas|washington|massachusetts|colorado|denver|atlanta|miami)\b", re.I),
    "United Kingdom": re.compile(
        r"\b(united kingdom|uk|u\.k\.|england|scotland|wales|london|manchester|edinburgh|cambridge|oxford"
        r"|bristol|birmingham|leeds)\b", re.I),
    "Canada": re.compile(r"\b(canada|toronto|vancouver|montreal|ottawa|calgary|waterloo|ontario|quebec)\b", re.I),
    "Australia": re.compile(r"\b(australia|sydney|melbourne|brisbane|perth|adelaide|canberra|nsw|victoria)\b", re.I),
}
_REMOTE = re.compile(r"\b(remote|work from home|wfh|anywhere|worldwide|distributed)\b", re.I)
_ONSITE_ONLY = re.compile(r"\b(on-?site|in[- ]office|hybrid)\b", re.I)
# Remote, but only for people already allowed to work there.
_LOCAL_ONLY = re.compile(
    r"(must (be|reside|live) (located |based )?in (the )?(us|usa|united states|uk|united kingdom|canada|australia|eu|europe)"
    r"|(authori[sz]ed|eligible|legally (able|permitted)) to work in (the )?(us|usa|united states|uk|united kingdom|canada|australia|eu)"
    r"|(us|u\.s\.) citizens?( or green card| only)|green card|security clearance|no (visa )?sponsorship"
    r"|(unable|not able|cannot|can ?not|will not|won't|do not|don't) (to )?(provide |offer )?(visa )?sponsor"
    r"|without (the need for )?(visa )?sponsorship|sponsorship (is )?not (available|provided|offered)"
    r"|only (candidates|applicants) (based|located|residing) in)", re.I,
)
_SPONSORS = re.compile(
    r"(visa sponsorship (is )?(available|provided|offered)|we (will |can |do )?sponsor|will sponsor"
    r"|sponsorship (is )?(available|provided|offered)|offer(s|ing)? (visa )?sponsorship|h-?1b sponsor"
    r"|relocation (support|assistance|package|help|is provided)|visa (support|assistance))", re.I,
)
_FOREIGN_LANGUAGES = (
    "german", "french", "spanish", "dutch", "italian", "portuguese", "polish", "swedish", "danish",
    "norwegian", "finnish", "japanese", "korean", "mandarin", "chinese", "cantonese", "arabic", "hebrew",
    "russian", "turkish", "czech", "hungarian", "greek", "romanian", "thai", "vietnamese", "indonesian",
    "malay", "tagalog",
)
_LANGUAGE_NEED = re.compile(
    r"(fluent|fluency|proficien\w*|native|business[- ]level|working knowledge|professional working|written and spoken"
    r"|spoken and written|excellent|strong|very good|good command|c1|c2|b2)\W+(?:\w+\W+){0,4}?(?P<a>"
    + "|".join(_FOREIGN_LANGUAGES) + r")\b"
    r"|\b(?P<b>" + "|".join(_FOREIGN_LANGUAGES) + r")( language)?( skills| proficiency| fluency)?"
    r"\W+(?:\w+\W+){0,3}?(is |are )?(required|mandatory|a must|essential|necessary)", re.I,
)
_NATIVE_LANGUAGE_MARKERS = re.compile(
    r"\b(deutschkenntnisse|sprachkenntnisse|flie(ss|ß)end|wir suchen|ihre aufgaben|vous|nous recherchons"
    r"|buscamos|requisitos|cerchiamo|wij zoeken)\b", re.I,
)
_BAD_TERMS = re.compile(
    r"\b(unpaid|without (pay|salary|stipend)|no (stipend|salary|pay)\b|volunteer (role|position|basis)"
    r"|commission[- ]only|commission[- ]based( only)?|only commission|equity[- ]only|no fixed (salary|pay)"
    r"|(security|refundable|registration|joining|placement|processing) (deposit|fee|charges?)"
    r"|training (fee|charges?)\s*(of|:|-)?\s*(rs\.?|inr|₹|\$|\d)"
    r"|pay (a|the|an) (fee|deposit)|fee (is )?(required|payable)|pay to (apply|join))", re.I,
)
_EN_STOP = re.compile(r"\b(the|and|you|with|for|our|will|are|to|of|in|we|is|a)\b", re.I)


@dataclass
class PolicyDecision:
    skip: bool
    code: str = ""
    reason: str = ""


def load_policy(path: Path | None = None) -> dict[str, Any]:
    settings = dict(_DEFAULTS)
    try:
        import yaml

        cfg = path or Path(os.environ.get("JOBAGENT_AUTOMATION_CONFIG", "config/automation.yaml"))
        raw = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        section = raw.get("job_selection") or {}
        if isinstance(section, dict):
            settings.update({k: v for k, v in section.items() if k in _DEFAULTS})
    except Exception:
        pass
    return settings


def title_above_level(title: str) -> str | None:
    match = _LEVEL_TITLE.search(_MTS.sub("mts", title or ""))
    return match.group(1).lower() if match else None


_ISO = {"IN": "India", "US": "United States", "GB": "United Kingdom", "UK": "United Kingdom",
        "CA": "Canada", "AU": "Australia"}
_ISO_CODE = re.compile(r"(?<![A-Za-z])([A-Z]{2})(?![A-Za-z])")
# "Remote (KE)", "Remote - Germany": remote, but only inside that country.
_COUNTRY_REMOTE = re.compile(r"remote\s*[(\-–:]\s*(?P<c>[A-Za-z][A-Za-z .]+?)\s*\)?\s*$", re.I)

_OFF_TARGET_EXTRA = re.compile(
    r"\b(research(er)?s?|scientist|analyst|counsel|attorney|lawyer|paralegal|construction|civil|structural"
    r"|chemical|process engineer|quality inspector|technician|nurse|physician|teacher|tutor)\b", re.I,
)


_US_STATE = re.compile(
    r",\s*(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY"
    r"|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b(?!\s*,?\s*IN\b)"
)
# A foreign remote job is only reachable from India when the posting
# says it is open beyond that country.
_PLACES = r"(india|apac|asia|asia[- ]pacific|anywhere|worldwide|any country|any location|any time ?zone|all time ?zones)"
_OPEN_GLOBALLY = re.compile(
    r"(work (remotely )?from " + _PLACES
    + r"|(hire|hiring|recruit\w*)\s+(globally|worldwide|internationally|anywhere|across the world)"
    + r"|(hire|hiring|candidates|applicants|talent|people|team members)\W+(?:\w+\W+){0,4}?(from|in|across|based in) " + _PLACES
    + r"|remote\W+(?:\w+\W+){0,2}?(in|from|across|within) " + _PLACES
    + r"|\b(india|apac|asia)[- ]based|(location|region)s?\s*[:\-]\s*" + _PLACES
    + r"|\bremote\s*[(\-–,/]\s*" + _PLACES + r"|^\s*" + _PLACES + r"\b)", re.I,
)
_REMOTE_ROLE = re.compile(
    r"(this (role|position|job) is (fully |100% )?remote|fully remote|100% remote|remote[- ]first"
    r"|work from anywhere|remote (role|position|opportunity))", re.I,
)


def job_country(location: str) -> str | None:
    """The country a location string names; None when unknown or global."""
    text = location or ""
    if _INDIA.search(text):
        return "India"
    if _US_STATE.search(text):
        return "United States"
    codes = [_ISO.get(code, "other") for code in _ISO_CODE.findall(text)
             if code not in {"CA"} or not re.search(r"\bCA,\s*US\b", text)]
    if "India" in codes:
        return "India"
    for country, pattern in _COUNTRIES.items():
        if pattern.search(text):
            return country
    if codes:
        return codes[0]
    if re.search(r"\b(worldwide|anywhere|global)\b", text, re.I) or not text.strip():
        return None
    if re.fullmatch(r"\s*remote\s*", text, re.I):
        return None
    return "other"


def role_family_ok(title: str) -> str | None:
    """Why the title is outside the target role families, or None."""
    from apps.application_intelligence.resume.jd_skills import _OFF_TARGET_TITLE, _TARGET_TITLE

    text = title or ""
    if not text.strip():
        return None  # unknown title: the fit score still applies
    research_engineer = re.search(r"research engineer", text, re.I)
    off = _OFF_TARGET_TITLE.search(text) or (None if research_engineer else _OFF_TARGET_EXTRA.search(text))
    if off:
        return f"title is off-target ({off.group(0).lower()})"
    if not _TARGET_TITLE.search(text):
        return "title is not a software/AI engineering role"
    return None


def _geography(location: str, jd_text: str, settings: dict) -> PolicyDecision | None:
    country = job_country(location)
    if country in (None, settings["home_country"]):
        return None
    remote = bool(_REMOTE.search(location)) or (
        bool(_REMOTE_ROLE.search(jd_text or "")) and not _ONSITE_ONLY.search(location)
    )
    restricted = _LOCAL_ONLY.search(jd_text or "")
    in_country = _COUNTRY_REMOTE.search(location or "")
    if remote and in_country and not _INDIA.search(in_country.group("c")) and in_country.group("c").upper() != "IN":
        return PolicyDecision(True, "SELECT_GEOGRAPHY", f"remote only within {in_country.group('c').strip()}")
    if remote and not restricted and _OPEN_GLOBALLY.search(f"{location} {jd_text or ''}"):
        return None
    if country in settings["sponsor_countries"] and _SPONSORS.search(jd_text or "") and not restricted:
        return None
    if restricted:
        why = f"{country} job limited to local work authorisation ({restricted.group(0)[:50]!r})"
    elif remote:
        why = f"remote {country} job not stated as open to India or worldwide"
    else:
        why = f"{country} job is not remote and offers no visa sponsorship"
    return PolicyDecision(True, "SELECT_GEOGRAPHY", why)


def _language(jd_text: str, settings: dict) -> PolicyDecision | None:
    text = jd_text or ""
    spoken = {s.lower() for s in settings.get("spoken_languages", [])}
    for match in _LANGUAGE_NEED.finditer(text):
        raw = match.group("a") or match.group("b") or ""
        language = raw.lower()
        if not raw[:1].isupper():  # "polish", "turkish delight": not a language name
            continue
        if language and language not in spoken:
            return PolicyDecision(True, "SELECT_LANGUAGE", f"posting requires {language}")
    if len(text) >= 400:
        words = max(1, len(re.findall(r"\w+", text)))
        english_share = len(_EN_STOP.findall(text)) / words
        if english_share < 0.08 or len(_NATIVE_LANGUAGE_MARKERS.findall(text)) >= 2:
            return PolicyDecision(True, "SELECT_LANGUAGE", "posting is not written in English")
    return None


_NEGATED = re.compile(r"\b(never|no|not|don'?t|do not|does not|doesn'?t|without|zero|free of)\b[^.]{0,30}$", re.I)
_BENEFIT_TAIL = re.compile(r"^\s*(leave|time off|holidays?|vacation|days?)\b", re.I)


def bad_terms(jd_text: str) -> str | None:
    """The first unacceptable-terms phrase, ignoring negated mentions
    ("we never charge a placement fee") and benefits ("unpaid leave")."""
    text = jd_text or ""
    for match in _BAD_TERMS.finditer(text):
        before = text[max(0, match.start() - 40):match.start()]
        after = text[match.end():match.end() + 20]
        if _NEGATED.search(before) or _BENEFIT_TAIL.match(after):
            continue
        return match.group(0)
    return None


def evaluate(
    *,
    title: str,
    location: str = "",
    jd_text: str = "",
    fit: dict | None = None,
    settings: dict | None = None,
) -> PolicyDecision:
    """Decide whether to apply. ``fit`` is a ``FitReport.as_dict()``."""
    settings = settings or load_policy()
    if not settings.get("enabled", True):
        return PolicyDecision(False)
    level = title_above_level(title)
    if level:
        return PolicyDecision(True, "SELECT_TITLE_LEVEL", f"title is {level}-level")
    family = role_family_ok(title)
    if family:
        return PolicyDecision(True, "SELECT_ROLE_FAMILY", family)
    terms = bad_terms(jd_text)
    if terms:
        return PolicyDecision(True, "SELECT_BAD_TERMS", f"posting says {terms!r}")
    geography = _geography(location, jd_text, settings)
    if geography:
        return geography
    language = _language(jd_text, settings)
    if language:
        return language
    fit = fit or {}
    need = fit.get("years_required")
    if need is not None and float(need) > float(settings["max_years_required"]):
        return PolicyDecision(True, "SELECT_TOO_SENIOR", f"asks for {float(need):g}+ years")
    score = fit.get("score")
    if score is not None:
        junior = need is None or float(need) <= float(settings["junior_years"])
        floor = float(settings["min_fit_junior"] if junior else settings["min_fit"])
        if float(score) < floor:
            return PolicyDecision(
                True, "SELECT_LOW_FIT",
                f"fit={float(score):.2f} below {floor:.2f}; band={fit.get('band')} "
                f"missing={', '.join(fit.get('missing_required', [])[:6])}",
            )
    return PolicyDecision(False)
