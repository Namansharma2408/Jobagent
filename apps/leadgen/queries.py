"""Query template generation for the global search matrix.

The matrix is deliberately made of *narrow* queries: one title family,
one geography, one industry filter at most.  A single enormous Boolean
expression is both less precise and harder to audit.

Every generated query is a :class:`QueryPlanEntry`:

``text``
    the query string in the dialect of the target source;
``filters``
    the native filters (geography, current title, seniority, industry,
    company size) that the source supports - they are *not* encoded in
    the Boolean text when the platform has a native field for them;
``dimensions``
    which matrix slots took part in this query, for the audit trail.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
)


# ---------------------------------------------------------------------------
# Title families
# ---------------------------------------------------------------------------

#: persona -> list of narrow title groups.  Each group becomes its own
#: query; a group is never merged with another group.
TITLE_FAMILIES: dict[str, tuple[tuple[str, ...], ...]] = {
    PERSONA_TIER_A: (
        ("engineering manager", "software engineering manager", "senior engineering manager"),
        ("director of engineering", "head of engineering", "vp of engineering", "vp engineering"),
        ("cto", "chief technology officer"),
        (
            "technical lead",
            "lead software engineer",
            "engineering team lead",
            "head of software development",
            "development manager",
            "technical hiring manager",
        ),
    ),
    PERSONA_TIER_B: (
        ("technical recruiter", "senior technical recruiter", "it recruiter", "engineering recruiter"),
        (
            "technical talent acquisition partner",
            "technical talent acquisition manager",
            "talent acquisition partner",
            "talent acquisition lead",
        ),
        ("technical recruitment lead", "technical recruitment manager"),
    ),
    PERSONA_TIER_C: (
        ("founder", "co-founder", "cofounder", "technical co-founder"),
        ("ceo", "vp of technology", "head of technology", "director of software development"),
    ),
}

#: Optional technology specialisations that narrow a query further.
TECH_SPECIALIZATIONS: tuple[str, ...] = (
    "backend",
    "frontend",
    "platform",
    "devops",
    "infrastructure",
    "data",
    "machine learning",
    "security",
    "mobile",
)

#: Optional hiring-activity keywords.
HIRING_ACTIVITY_KEYWORDS: tuple[str, ...] = (
    "hiring",
    "job openings",
    "growing team",
)

SENIORITY_FILTERS: dict[str, tuple[str, ...]] = {
    PERSONA_TIER_A: ("manager", "director", "vp", "head", "chief", "owner"),
    PERSONA_TIER_B: ("individual_contributor", "manager", "lead"),
    PERSONA_TIER_C: ("founder", "chief", "vp", "head"),
}


# ---------------------------------------------------------------------------
# Localised titles
# ---------------------------------------------------------------------------

#: The language a country publishes its job titles in.  A query that
#: only uses the English phrase misses every hiring manager whose
#: profile is written in the local language, so the plan adds the local
#: synonyms of the titles it searches for.
LANGUAGE_BY_COUNTRY: dict[str, str] = {
    "Argentina": "es",
    "Australia": "en",
    "Austria": "de",
    "Belgium": "nl",
    "Brazil": "pt",
    "Bulgaria": "bg",
    "Canada": "en",
    "Chile": "es",
    "Colombia": "es",
    "Croatia": "hr",
    "Czechia": "cs",
    "Denmark": "da",
    "Egypt": "ar",
    "Estonia": "et",
    "Finland": "fi",
    "France": "fr",
    "Germany": "de",
    "Greece": "el",
    "Hungary": "hu",
    "Iceland": "is",
    "India": "en",
    "Indonesia": "id",
    "Ireland": "en",
    "Israel": "he",
    "Italy": "it",
    "Japan": "ja",
    "Kenya": "en",
    "Latvia": "lv",
    "Lithuania": "lt",
    "Luxembourg": "fr",
    "Malaysia": "en",
    "Mexico": "es",
    "Morocco": "fr",
    "Netherlands": "nl",
    "New Zealand": "en",
    "Nigeria": "en",
    "Norway": "no",
    "Philippines": "en",
    "Poland": "pl",
    "Portugal": "pt",
    "Romania": "ro",
    "Saudi Arabia": "ar",
    "Singapore": "en",
    "Slovakia": "sk",
    "Slovenia": "sl",
    "South Africa": "en",
    "South Korea": "ko",
    "Spain": "es",
    "Sweden": "sv",
    "Switzerland": "de",
    "Taiwan": "zh",
    "Thailand": "en",
    "Turkey": "tr",
    "Ukraine": "uk",
    "United Arab Emirates": "ar",
    "United Kingdom": "en",
    "United States": "en",
    "Uruguay": "es",
    "Vietnam": "vi",
}

#: The local wording of the titles the matrix searches for.  Only the
#: hiring-manager titles are translated: a synonym that is not a
#: technical hiring role would dilute the query.
TITLE_SYNONYMS_BY_LANGUAGE: dict[str, dict[str, tuple[str, ...]]] = {
    "de": {
        "engineering manager": ("Entwicklungsleiter", "Leiter Softwareentwicklung"),
        "director of engineering": ("Leiter Softwareentwicklung", "Direktor Softwareentwicklung"),
        "head of engineering": ("Leiter der Entwicklung", "Head of Engineering"),
        "cto": ("CTO", "Chief Technology Officer", "Technischer Vorstand"),
        "technical recruiter": ("Technical Recruiter", "IT Recruiter"),
        "talent acquisition partner": ("Talent Acquisition Partner", "Recruiting Partner"),
        "founder": ("Gründer", "Mitgründer", "Gründer und CEO"),
        "ceo": ("Geschäftsführer", "CEO"),
    },
    "fr": {
        "engineering manager": ("responsable du développement", "manager de l'ingénierie"),
        "director of engineering": ("directeur de l'ingénierie", "directeur du développement"),
        "head of engineering": ("responsable de l'ingénierie", "directeur technique"),
        "cto": ("directeur technique", "CTO"),
        "technical recruiter": ("recruteur technique", "consultant en recrutement tech"),
        "talent acquisition partner": ("partner talent acquisition", "responsable recrutement"),
        "founder": ("fondateur", "cofondateur"),
        "ceo": ("directeur général", "PDG"),
    },
    "es": {
        "engineering manager": ("responsable de ingeniería", "gestor de ingeniería"),
        "director of engineering": ("director de ingeniería", "directora de ingeniería"),
        "head of engineering": ("responsable de desarrollo", "jefe de ingeniería"),
        "cto": ("director de tecnología", "CTO"),
        "technical recruiter": ("reclutador técnico", "recruiter tech"),
        "talent acquisition partner": ("partner de selección de personal", "responsable de talento"),
        "founder": ("fundador", "cofundador"),
        "ceo": ("director ejecutivo", "CEO"),
    },
    "pt": {
        "engineering manager": ("gerente de engenharia", "coordenador de engenharia"),
        "director of engineering": ("diretor de engenharia", "diretor de desenvolvimento"),
        "head of engineering": ("head de engenharia", "líder de engenharia"),
        "cto": ("diretor de tecnologia", "CTO"),
        "technical recruiter": ("recrutador técnico", "recrutador de TI"),
        "talent acquisition partner": ("analista de talentos", "parceiro de talent acquisition"),
        "founder": ("fundador", "cofundador"),
        "ceo": ("diretor executivo", "CEO"),
    },
    "it": {
        "engineering manager": ("responsabile sviluppo", "engineering manager"),
        "director of engineering": ("direttore dell'ingegneria", "direttore dello sviluppo"),
        "head of engineering": ("responsabile dell'ingegneria", "head of engineering"),
        "cto": ("direttore tecnologico", "CTO"),
        "technical recruiter": ("recruiter tecnico", "technical recruiter"),
        "founder": ("fondatore", "cofondatore"),
        "ceo": ("amministratore delegato", "CEO"),
    },
    "nl": {
        "engineering manager": ("engineering manager", "hoofd engineering"),
        "director of engineering": ("directeur engineering", "hoofd softwareontwikkeling"),
        "head of engineering": ("hoofd engineering", "engineering lead"),
        "cto": ("chief technology officer", "CTO"),
        "technical recruiter": ("technical recruiter", "IT recruiter"),
        "founder": ("oprichter", "medeoprichter"),
        "ceo": ("directeur", "CEO"),
    },
    "pl": {
        "engineering manager": ("kierownik zespołu programistycznego", "engineering manager"),
        "director of engineering": ("dyrektor inżynierii", "dyrektor rozwoju"),
        "head of engineering": ("szef inżynierii", "head of engineering"),
        "cto": ("dyrektor techniczny", "CTO"),
        "technical recruiter": ("technical recruiter", "rekruter techniczny"),
        "founder": ("założyciel", "współzałożyciel"),
        "ceo": ("prezes", "CEO"),
    },
    "sv": {
        "engineering manager": ("engineering manager", "utvecklingschef"),
        "director of engineering": ("direktör för engineering", "utvecklingsdirektör"),
        "head of engineering": ("chef för utveckling", "head of engineering"),
        "cto": ("CTO", "chef teknologi"),
        "technical recruiter": ("technical recruiter", "teknisk rekryterare"),
        "founder": ("grundare", "medgrundare"),
        "ceo": ("vd", "CEO"),
    },
    "ja": {
        "engineering manager": ("開発部長", "エンジニアリングマネージャー"),
        "director of engineering": ("技術部長", "開発本部長"),
        "head of engineering": (" CTO", "開発責任者"),
        "cto": ("最高技術責任者", "CTO"),
        "technical recruiter": ("技術採用担当", "エンジニアリクルーター"),
        "founder": ("創業者", "共同創業者"),
        "ceo": ("代表取締役社長", "CEO"),
    },
    "zh": {
        "engineering manager": ("研发经理", "工程经理"),
        "director of engineering": ("研发总监", "技术总监"),
        "head of engineering": ("研发主管", "技术负责人"),
        "cto": ("首席技术官", "CTO"),
        "technical recruiter": ("技术招聘", "技术猎头"),
        "founder": ("创始人", "联合创始人"),
        "ceo": ("首席执行官", "CEO"),
    },
    "ko": {
        "engineering manager": ("개발 매니저", "엔지니어링 매니저"),
        "director of engineering": ("개발 총괄", "엔지니어링 디렉터"),
        "head of engineering": ("개발 책임자", "CTO"),
        "cto": ("최고기술책임자", "CTO"),
        "technical recruiter": ("기술 채용 담당자", "테크 리크루터"),
        "founder": ("창업자", "공동 창업자"),
        "ceo": ("대표이사", "CEO"),
    },
    "ru": {
        "engineering manager": ("руководитель разработки", "менеджер по разработке"),
        "director of engineering": ("директор по разработке", "технический директор"),
        "head of engineering": ("руководитель инженерной команды", "CTO"),
        "cto": ("CTO", "технический директор"),
        "technical recruiter": ("технический рекрутер", "рекрутер по ИТ"),
        "founder": ("основатель", "сооснователь"),
        "ceo": ("генеральный директор", "CEO"),
    },
    "tr": {
        "engineering manager": ("yazılım müdürü", "mühendislik müdürü"),
        "director of engineering": ("teknoloji direktörü", "yazılım direktörü"),
        "head of engineering": ("mühendislik başkanı", "teknoloji lideri"),
        "cto": ("CTO", "teknoloji genel müdürü"),
        "technical recruiter": ("teknik işe alım uzmanı", "IT rekrutör"),
        "founder": ("kurucu", "eş kurucu"),
        "ceo": ("genel müdür", "CEO"),
    },
    "ar": {
        "engineering manager": ("مدير الهندسة", "مدير التطوير"),
        "director of engineering": ("مدير الهندسة", "رئيس قسم الهندسة"),
        "head of engineering": ("رئيس الهندسة", "مدير الهندسة"),
        "cto": ("المدير التقني", "CTO"),
        "technical recruiter": ("مسؤول التوظيف التقني", "باحث عن موظفين تقنيين"),
        "talent acquisition partner": ("شريك اكتساب المواهب", "مدير التوظيف"),
        "founder": ("مؤسس", "شريك مؤسس"),
        "ceo": ("الرئيس التنفيذي", "CEO"),
    },
    "he": {
        "engineering manager": ("מנהל הנדסה", "מנהל פיתוח"),
        "director of engineering": ("מנהל הנדסה", "מנהל טכנולוגיות"),
        "head of engineering": ("ראש צוות הנדסה", "CTO"),
        "cto": ("מנהל טכנולוגיות", "CTO"),
        "technical recruiter": ("מנהל גיוס טכני", "מגייס טכני"),
        "founder": ("מייסד", "שותף מייסד"),
        "ceo": ("מנהל כללי", "CEO"),
    },
    "id": {
        "engineering manager": ("manajer rekayasa perangkat lunak", "manajer engineering"),
        "director of engineering": ("direktur rekayasa", "kepala rekayasa"),
        "head of engineering": ("kepala tim rekayasa", "CTO"),
        "cto": ("CTO", "direktur teknologi"),
        "technical recruiter": ("recruiter teknis", "manajer perekrutan teknis"),
        "founder": ("pendiri", "co-founder"),
        "ceo": ("direktur utama", "CEO"),
    },
    "vi": {
        "engineering manager": ("quản lý kỹ thuật", "trưởng nhóm phát triển"),
        "director of engineering": ("giám đốc kỹ thuật", "giám đốc phát triển"),
        "head of engineering": ("trưởng bộ phận kỹ thuật", "CTO"),
        "cto": ("CTO", "giám đốc công nghệ"),
        "technical recruiter": ("nhà tuyển dụng kỹ thuật", "chuyên viên tuyển dụng IT"),
        "founder": ("nhà sáng lập", "đồng sáng lập"),
        "ceo": ("giám đốc điều hành", "CEO"),
    },
}


def localized_titles(entry: QueryPlanEntry) -> tuple[str, ...]:
    """The local wording of the titles a plan entry searches for.

    The synonyms are only used when the *country* of the entry has a
    known language; an English query keeps its English wording.
    """
    language = (entry.filters or {}).get("language")
    if not language:
        language = LANGUAGE_BY_COUNTRY.get(entry.country or "")
    if not language:
        return ()
    synonyms = TITLE_SYNONYMS_BY_LANGUAGE.get(language) or {}
    result: list[str] = []
    for phrase in entry.title_group:
        for synonym in synonyms.get(phrase, ()):  # type: ignore[arg-type]
            if synonym not in result:
                result.append(synonym)
    return tuple(result)


@dataclass
class QueryPlanEntry:
    """One planned query."""

    persona: str
    title_group: tuple[str, ...]
    country: str | None = None
    region: str | None = None
    industry: str | None = None
    size_band: str | None = None
    tech_specialization: str | None = None
    hiring_activity: str | None = None
    seniority: str | None = None
    dialect: str = "plain"
    filters: dict = field(default_factory=dict)
    dimensions: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        return render_query(self)

    @property
    def fingerprint(self) -> str:
        """Stable id of the query shape (ignores the source)."""
        payload = "|".join(
            [
                self.persona,
                ",".join(self.title_group),
                self.country or "",
                self.region or "",
                self.industry or "",
                self.size_band or "",
                self.tech_specialization or "",
                self.hiring_activity or "",
                self.seniority or "",
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


# ---------------------------------------------------------------------------
# Dialects
# ---------------------------------------------------------------------------

#: Dialects that support a native geography filter.
NATIVE_LOCATION_DIALECTS = {"linkedin", "licensed_api", "csv_import"}

#: Dialects that support a native industry filter.
NATIVE_INDUSTRY_DIALECTS = {"linkedin", "licensed_api"}

#: Dialects that support a native company-size filter.
NATIVE_SIZE_DIALECTS = {"linkedin", "licensed_api"}

#: The site restriction of the ``web`` dialect for a person profile.
WEB_PROFILE_SITE = "linkedin.com/in/"

#: The site restriction of the ``web`` dialect for a company page.
WEB_COMPANY_SITE = "linkedin.com/company/"

#: The keyword that puts a query into the software industry.  A public
#: search index has no industry filter, so the industry is part of the
#: query text - it narrows the result to the employers the matrix is
#: about.
INDUSTRY_KEYWORDS: dict[str, str] = {
    "Software & SaaS": "software",
    "Cloud & Developer Tools": "cloud platform",
    "Cybersecurity": "cybersecurity",
    "Fintech & Payments": "fintech payments",
    "AI & Data Infrastructure": "AI machine learning platform",
    "Enterprise Software": "enterprise software B2B",
    "E-commerce Technology": "e-commerce marketplace",
    "Data & Analytics Platforms": "data analytics platform",
    "IT Consulting & Product Engineering": "software consultancy",
    "Telecommunications Software": "telecom software",
    "Health Technology": "healthtech software",
    "Other Technology": "software",
}


def industry_keyword(industry: str | None) -> str:
    """The search keyword of an industry ("" when there is none)."""
    if not industry:
        return ""
    return INDUSTRY_KEYWORDS.get(industry, industry.split(" & ")[0].strip())


def _quote(phrase: str, dialect: str) -> str:
    phrase = phrase.strip()
    if not phrase:
        return ""
    if dialect == "linkedin":
        return f'"{phrase}"'
    return f'"{phrase}"' if " " in phrase else phrase


def render_web_query(entry: QueryPlanEntry) -> str:
    """Render a plan entry as a public web-search query.

    The query is restricted to the professional-profile path of the
    professional network, so the results are profile URLs and not
    articles that merely mention the network.  The geography is part of
    the text because a public search index has no native location
    filter; it is a *hint* and never a guarantee - the country of a
    record is only recorded when the collected record itself exposes it.

    The query also carries the **local wording** of the titles it
    searches for (a hiring manager in Germany or Brazil writes their
    title in the local language) and the keyword of the industry, so
    the matrix reaches far beyond the English-speaking world.
    """
    filters = entry.filters or {}
    if filters.get("channel") == "company_site":
        name = filters.get("company_name") or ""
        return f'public team page of "{name}"'
    site = filters.get("site") or WEB_PROFILE_SITE
    phrases = [p for p in entry.title_group if p and p != "company"]
    phrases.extend(p for p in localized_titles(entry) if p)
    if not phrases:
        return ""
    # The same title must not appear twice in the OR group.
    unique: list[str] = []
    for phrase in phrases:
        if phrase not in unique:
            unique.append(phrase)
    group = " OR ".join(f'"{phrase}"' for phrase in unique)
    text = f"site:{site} ({group})"
    keyword = industry_keyword(entry.industry)
    if keyword:
        text = f"{text} {keyword}"
    if entry.tech_specialization:
        text = f"{text} {entry.tech_specialization}"
    if entry.country:
        text = f"{text} {entry.country}"
    return text


def render_query(entry: QueryPlanEntry) -> str:
    """Render the Boolean text of a query for its dialect.

    ``linkedin``
        Phrase groups joined with ``OR`` inside parentheses, plus an
        optional ``AND`` clause for the hiring-activity keyword.  Native
        filters (location, current title, seniority, industry, company
        size) are *not* encoded in the text - the platform has dedicated
        fields for them and they are recorded in ``filters``.
    ``web``
        A public search query restricted to the professional-profile
        path of the professional network.
    ``plain``
        A quoted phrase list for generic HTTP search APIs.
    """
    phrases = [p for p in entry.title_group if p]
    if not phrases:
        return ""
    if entry.dialect == "web":
        return render_web_query(entry)
    if entry.dialect == "linkedin":
        rendered = " OR ".join(_quote(p, entry.dialect) for p in phrases)
        text = f"({rendered})"
        if entry.hiring_activity:
            text = f"{text} AND \"{entry.hiring_activity}\""
        return text
    if entry.dialect == "plain":
        return ", ".join(_quote(p, entry.dialect) for p in phrases)
    # Generic dialects: a simple OR group.
    rendered = " OR ".join(_quote(p, entry.dialect) for p in phrases)
    text = f"({rendered})"
    if entry.hiring_activity:
        text = f"{text} AND \"{entry.hiring_activity}\""
    return text


def build_filters(entry: QueryPlanEntry) -> dict:
    """Native filters for a query, limited to what the dialect supports."""
    filters: dict = {}
    if entry.country and entry.dialect in NATIVE_LOCATION_DIALECTS:
        filters["location"] = entry.country
    if entry.region and entry.dialect in NATIVE_LOCATION_DIALECTS:
        filters["region"] = entry.region
    if entry.industry and entry.dialect in NATIVE_INDUSTRY_DIALECTS:
        filters["industry"] = entry.industry
    if entry.size_band and entry.dialect in NATIVE_SIZE_DIALECTS:
        filters["company_size"] = entry.size_band
    if entry.seniority:
        filters["seniority"] = [
            level.strip() for level in str(entry.seniority).split(",") if level.strip()
        ]
    if entry.title_group:
        filters["current_title"] = list(entry.title_group)
    if entry.tech_specialization:
        filters["tech_specialization"] = entry.tech_specialization
    return filters


def plan_queries(
    *,
    personas: list[str],
    countries: list[str],
    region_of: dict[str, str] | None = None,
    industries: list[str] | None = None,
    size_bands: list[str] | None = None,
    tech_specializations: list[str] | None = None,
    hiring_activity: bool = False,
    dialect: str = "linkedin",
    dimensions: tuple[str, ...] = ("persona", "country", "title_group"),
    max_queries: int | None = None,
) -> list[QueryPlanEntry]:
    """Generate the global search matrix.

    ``dimensions`` selects which slots are crossed.  The default crosses
    persona, country and title group; industry and size band are
    recorded as filters (not crossed) so the plan stays reviewable.
    """
    region_of = region_of or {}
    entries: list[QueryPlanEntry] = []
    for persona in personas:
        for group in TITLE_FAMILIES.get(persona, ()):  # narrow title groups
            for country in countries or [None]:
                base = QueryPlanEntry(
                    persona=persona,
                    title_group=group,
                    country=country,
                    region=region_of.get(country or ""),
                    seniority=",".join(SENIORITY_FILTERS.get(persona, ())) or None,
                    dialect=dialect,
                )
                variants: list[QueryPlanEntry] = [base]
                if "industry" in dimensions and industries:
                    variants = []
                    for industry in industries:
                        variant = QueryPlanEntry(**{**base.__dict__, "industry": industry})
                        variants.append(variant)
                if "size_band" in dimensions and size_bands:
                    expanded = []
                    for variant in variants:
                        for band in size_bands:
                            expanded.append(QueryPlanEntry(**{**variant.__dict__, "size_band": band}))
                    variants = expanded
                if "tech" in dimensions and tech_specializations:
                    expanded = []
                    for variant in variants:
                        for tech in tech_specializations:
                            expanded.append(
                                QueryPlanEntry(**{**variant.__dict__, "tech_specialization": tech})
                            )
                    variants = expanded
                if hiring_activity:
                    expanded = []
                    for variant in variants:
                        expanded.append(
                            QueryPlanEntry(
                                **{
                                    **variant.__dict__,
                                    "hiring_activity": HIRING_ACTIVITY_KEYWORDS[0],
                                }
                            )
                        )
                    variants = expanded
                for variant in variants:
                    variant.filters = build_filters(variant)
                    variant.dimensions = tuple(dimensions)
                entries.extend(variants)
                if max_queries is not None and len(entries) >= max_queries:
                    return entries[:max_queries]
    return entries


def seniority_for(persona: str) -> tuple[str, ...]:
    return SENIORITY_FILTERS.get(persona, ())


def describe_entry(entry: QueryPlanEntry) -> str:
    """One-line human description of a planned query."""
    parts = [entry.persona, "+".join(entry.title_group)]
    if entry.country:
        parts.append(entry.country)
    if entry.industry:
        parts.append(entry.industry)
    if entry.size_band:
        parts.append(entry.size_band)
    if entry.tech_specialization:
        parts.append(entry.tech_specialization)
    return " | ".join(parts)


def sanitize_query_text(text: str) -> str:
    """Collapse whitespace so a query text is stable for de-duplication."""
    return re.sub(r"\s+", " ", text or "").strip()
