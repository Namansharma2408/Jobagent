"""Global country / region metadata for the discovery matrix.

The matrix is data, not code: every country carries a region, an ISO
code and a set of aliases used by the resolver.  A country that is not
listed is still supported (``resolve_country`` returns the cleaned
input with an ``unknown`` region) so the matrix is never a closed set.

Ambiguity is explicit.  ``"Georgia"`` (country) and ``"Georgia"``
(US state) are the same string; the resolver returns
``("ambiguous", ...)`` instead of guessing.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


REGION_NORTH_AMERICA = "North America"
REGION_LATIN_AMERICA = "Latin America"
REGION_EUROPE = "Europe"
REGION_MENA = "Middle East & Africa"
REGION_APAC = "Asia-Pacific"

ALL_REGIONS = (
    REGION_NORTH_AMERICA,
    REGION_LATIN_AMERICA,
    REGION_EUROPE,
    REGION_MENA,
    REGION_APAC,
)


@dataclass(frozen=True)
class Country:
    name: str
    iso2: str
    region: str
    aliases: tuple[str, ...] = field(default_factory=tuple)


#: Country metadata.  Aliases cover the spellings that appear in job
#: boards and company databases ("UK", "UAE", "Holland", "CZ", ...).
COUNTRIES: tuple[Country, ...] = (
    # -- North America ----------------------------------------------------
    Country("United States", "US", REGION_NORTH_AMERICA, ("usa", "united states of america", "us", "u.s.", "u.s.a.")),
    Country("Canada", "CA", REGION_NORTH_AMERICA, ("canada",)),
    Country("Mexico", "MX", REGION_NORTH_AMERICA, ("mexico", "méxico")),
    # -- Latin America ----------------------------------------------------
    Country("Brazil", "BR", REGION_LATIN_AMERICA, ("brasil", "brazil")),
    Country("Argentina", "AR", REGION_LATIN_AMERICA, ("argentina",)),
    Country("Chile", "CL", REGION_LATIN_AMERICA, ("chile",)),
    Country("Colombia", "CO", REGION_LATIN_AMERICA, ("colombia",)),
    Country("Peru", "PE", REGION_LATIN_AMERICA, ("peru", "perú")),
    Country("Uruguay", "UY", REGION_LATIN_AMERICA, ("uruguay",)),
    Country("Costa Rica", "CR", REGION_LATIN_AMERICA, ("costa rica",)),
    # -- Europe -----------------------------------------------------------
    Country("United Kingdom", "GB", REGION_EUROPE, ("uk", "u.k.", "great britain", "britain", "england", "scotland", "wales", "northern ireland")),
    Country("Ireland", "IE", REGION_EUROPE, ("ireland", "éire", "eire")),
    Country("Germany", "DE", REGION_EUROPE, ("germany", "deutschland", "de")),
    Country("France", "FR", REGION_EUROPE, ("france",)),
    Country("Netherlands", "NL", REGION_EUROPE, ("netherlands", "the netherlands", "holland")),
    Country("Belgium", "BE", REGION_EUROPE, ("belgium", "belgië", "belgique")),
    Country("Luxembourg", "LU", REGION_EUROPE, ("luxembourg",)),
    Country("Switzerland", "CH", REGION_EUROPE, ("switzerland", "schweiz", "suisse")),
    Country("Austria", "AT", REGION_EUROPE, ("austria", "österreich", "osterreich")),
    Country("Spain", "ES", REGION_EUROPE, ("spain", "españa", "espana")),
    Country("Portugal", "PT", REGION_EUROPE, ("portugal",)),
    Country("Italy", "IT", REGION_EUROPE, ("italy", "italia")),
    Country("Sweden", "SE", REGION_EUROPE, ("sweden", "sverige")),
    Country("Norway", "NO", REGION_EUROPE, ("norway", "norge")),
    Country("Denmark", "DK", REGION_EUROPE, ("denmark", "danmark")),
    Country("Finland", "FI", REGION_EUROPE, ("finland", "suomi")),
    Country("Iceland", "IS", REGION_EUROPE, ("iceland",)),
    Country("Estonia", "EE", REGION_EUROPE, ("estonia",)),
    Country("Latvia", "LV", REGION_EUROPE, ("latvia",)),
    Country("Lithuania", "LT", REGION_EUROPE, ("lithuania",)),
    Country("Poland", "PL", REGION_EUROPE, ("poland", "polska")),
    Country("Czechia", "CZ", REGION_EUROPE, ("czechia", "czech republic", "czechia")),
    Country("Slovakia", "SK", REGION_EUROPE, ("slovakia",)),
    Country("Hungary", "HU", REGION_EUROPE, ("hungary", "magyarország")),
    Country("Romania", "RO", REGION_EUROPE, ("romania", "românia")),
    Country("Bulgaria", "BG", REGION_EUROPE, ("bulgaria",)),
    Country("Greece", "GR", REGION_EUROPE, ("greece",)),
    Country("Croatia", "HR", REGION_EUROPE, ("croatia",)),
    Country("Serbia", "RS", REGION_EUROPE, ("serbia",)),
    Country("Slovenia", "SI", REGION_EUROPE, ("slovenia",)),
    Country("Ukraine", "UA", REGION_EUROPE, ("ukraine",)),
    Country("Belarus", "BY", REGION_EUROPE, ("belarus",)),
    Country("Cyprus", "CY", REGION_EUROPE, ("cyprus",)),
    Country("Malta", "MT", REGION_EUROPE, ("malta",)),
    # -- Middle East & Africa --------------------------------------------
    Country("United Arab Emirates", "AE", REGION_MENA, ("uae", "u.a.e.", "dubai", "abu dhabi")),
    Country("Saudi Arabia", "SA", REGION_MENA, ("saudi", "saudi arabia", "riyadh")),
    Country("Israel", "IL", REGION_MENA, ("israel",)),
    Country("Qatar", "QA", REGION_MENA, ("qatar", "doha")),
    Country("Kuwait", "KW", REGION_MENA, ("kuwait",)),
    Country("Bahrain", "BH", REGION_MENA, ("bahrain",)),
    Country("Oman", "OM", REGION_MENA, ("oman", "muscat")),
    Country("Jordan", "JO", REGION_MENA, ("jordan",)),
    Country("Lebanon", "LB", REGION_MENA, ("lebanon",)),
    Country("Türkiye", "TR", REGION_MENA, ("turkey", "türkiye", "turkiye", "turkiye")),
    Country("Egypt", "EG", REGION_MENA, ("egypt",)),
    Country("South Africa", "ZA", REGION_MENA, ("south africa", "joburg", "johannesburg")),
    Country("Nigeria", "NG", REGION_MENA, ("nigeria", "lagos", "abuja")),
    Country("Kenya", "KE", REGION_MENA, ("kenya", "nairobi")),
    Country("Ghana", "GH", REGION_MENA, ("ghana", "accra")),
    Country("Morocco", "MA", REGION_MENA, ("morocco",)),
    Country("Tunisia", "TN", REGION_MENA, ("tunisia",)),
    Country("Algeria", "DZ", REGION_MENA, ("algeria",)),
    Country("Ethiopia", "ET", REGION_MENA, ("ethiopia",)),
    Country("Tanzania", "TZ", REGION_MENA, ("tanzania",)),
    Country("Uganda", "UG", REGION_MENA, ("uganda",)),
    Country("Rwanda", "RW", REGION_MENA, ("rwanda",)),
    Country("Zambia", "ZM", REGION_MENA, ("zambia",)),
    Country("Senegal", "SN", REGION_MENA, ("senegal",)),
    Country("Ivory Coast", "CI", REGION_MENA, ("ivory coast", "cote d'ivoire", "côte d'ivoire")),
    # -- Asia-Pacific -----------------------------------------------------
    Country("India", "IN", REGION_APAC, ("india", "bharat", "indien")),
    Country("Singapore", "SG", REGION_APAC, ("singapore", "sgp")),
    Country("Australia", "AU", REGION_APAC, ("australia", "aus", "aussie")),
    Country("New Zealand", "NZ", REGION_APAC, ("new zealand", "nz", "aotearoa")),
    Country("Japan", "JP", REGION_APAC, ("japan", "nippon", "日本")),
    Country("South Korea", "KR", REGION_APAC, ("korea", "south korea", "republic of korea", "대한민국")),
    Country("Indonesia", "ID", REGION_APAC, ("indonesia", "jakarta")),
    Country("Malaysia", "MY", REGION_APAC, ("malaysia", "kuala lumpur")),
    Country("Thailand", "TH", REGION_APAC, ("thailand", "bangkok")),
    Country("Vietnam", "VN", REGION_APAC, ("vietnam", "viet nam", "hanoi")),
    Country("Philippines", "PH", REGION_APAC, ("philippines", "manila")),
    Country("Taiwan", "TW", REGION_APAC, ("taiwan",)),
    Country("Hong Kong", "HK", REGION_APAC, ("hong kong", "hongkong", "hk")),
    Country("Pakistan", "PK", REGION_APAC, ("pakistan",)),
    Country("Bangladesh", "BD", REGION_APAC, ("bangladesh",)),
    Country("Sri Lanka", "LK", REGION_APAC, ("sri lanka",)),
    Country("Nepal", "NP", REGION_APAC, ("nepal",)),
    Country("Mongolia", "MN", REGION_APAC, ("mongolia",)),
    Country("Myanmar", "MM", REGION_APAC, ("myanmar", "burma")),
    Country("Cambodia", "KH", REGION_APAC, ("cambodia",)),
    Country("Brunei", "BN", REGION_APAC, ("brunei",)),
    Country("Kazakhstan", "KZ", REGION_APAC, ("kazakhstan",)),
    Country("Uzbekistan", "UZ", REGION_APAC, ("uzbekistan",)),
)


def _fold(value: str) -> str:
    """Case-, accent- and punctuation-insensitive comparison key."""
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


#: alias -> country lookup, built once.
_ALIAS_INDEX: dict[str, Country] = {}
for _country in COUNTRIES:
    for _alias in (_country.name, _country.iso2, *_country.aliases):
        _key = _fold(_alias)
        if not _key:
            continue
        _ALIAS_INDEX.setdefault(_key, _country)

#: Strings that resolve to more than one country.
AMBIGUOUS = {
    _fold("georgia"): "Country or US state - ambiguous",
    _fold("guinea"): "Guinea / Papua New Guinea / Equatorial Guinea - ambiguous",
    _fold("dominican republic"): "Dominican Republic (DO) / Dominican Republic (US territory) - ambiguous",
    _fold("ireland"): "Republic of Ireland (IE) / Northern Ireland (GB) - ambiguous",
}


def country_names() -> list[str]:
    """Return the canonical names of every supported country."""
    seen: list[str] = []
    for country in COUNTRIES:
        if country.name not in seen:
            seen.append(country.name)
    return seen


def countries_by_region() -> dict[str, list[str]]:
    """Return ``{region: [country names]}`` for the search matrix."""
    matrix: dict[str, list[str]] = {region: [] for region in ALL_REGIONS}
    for country in COUNTRIES:
        bucket = matrix.setdefault(country.region, [])
        if country.name not in bucket:
            bucket.append(country.name)
    return matrix


def region_for_country(name: str | None) -> str | None:
    """Return the region of ``name`` or ``None`` when it is unknown."""
    country = lookup_country(name)
    return country.region if country else None


def lookup_country(name: str | None) -> Country | None:
    """Resolve a country name / alias / ISO code to a :class:`Country`."""
    key = _fold(name or "")
    if not key:
        return None
    return _ALIAS_INDEX.get(key)


def resolve_country(name: str | None) -> tuple[str | None, str | None, str | None]:
    """Resolve a free-form location string.

    Returns ``(country_name, region, status)`` where ``status`` is one of:

    ``resolved``
        the country is known;
    ``ambiguous``
        the string matches more than one country - the caller must not
        guess;
    ``unknown``
        the string carries no usable country information.
    """
    raw = (name or "").strip()
    if not raw:
        return None, None, "unknown"
    key = _fold(raw)
    if key in AMBIGUOUS:
        return None, None, "ambiguous"
    country = lookup_country(raw)
    if country:
        return country.name, country.region, "resolved"
    # A location string often contains the country as one token
    # ("Berlin, Germany", "Remote - Germany").  Look for a known country
    # inside the string, longest alias first so "United Kingdom" wins over
    # a stray "uk" inside another word.
    tokens = key.split()
    best: Country | None = None
    best_len = 0
    for alias, candidate in _ALIAS_INDEX.items():
        if len(alias) < 3:
            continue
        if alias in tokens and len(alias) > best_len:
            best, best_len = candidate, len(alias)
    if best is not None:
        return best.name, best.region, "resolved"
    return None, None, "unknown"


def split_location(location: str | None) -> tuple[str | None, str | None, str | None]:
    """Split ``"Berlin, Germany"`` into ``(city, country, region)``."""
    raw = (location or "").strip()
    if not raw:
        return None, None, None
    country, region, status = resolve_country(raw)
    if status != "resolved":
        return None, None, None
    head = raw.split(",")[0].strip()
    city = head if head and _fold(head) != _fold(country) else None
    return city or None, country, region
