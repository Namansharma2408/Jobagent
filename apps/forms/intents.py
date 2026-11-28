"""Multilingual question-intent detection with fact-backed answers.

This layer sits between the deterministic alias resolver
(``apps.forms.resolver``) and human-in-the-loop. It recognises the
*shape* of the everyday screening questions that the English-only alias
tables miss — "wie viele jahre erfahrung haben sie mit: java?",
"what is your ctc?", "quel est votre niveau en anglais ?" — and answers
them only from canonical applicant facts.

Contract:

* Never invent a value. Every answer comes from a stored fact; a missing
  fact returns ``None`` so the field goes to HITL.
* Refuse when a qualifier cannot be honoured from the facts (for example
  "excluding internships", "fixed salary only", a foreign currency or an
  hourly rate).
* Every intent has a canonical ``memory_key``. When the applicant answers
  a question through HITL, ``apps.forms.answer_learning`` stores the answer
  under that key, so the same intent in any wording or language is
  answered automatically next time.

Stdlib only.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Callable, Iterable

Lookup = Callable[[str], Any]


# ====================================================================
# Normalisation
# ====================================================================

def fold(text: object) -> str:
    """Lowercase, strip accents (é -> e, ü -> u), keep CJK, collapse spaces."""
    raw = str(text or "").replace("’", "'").replace("‘", "'")
    raw = raw.replace("–", "-").replace("—", "-").replace("\xa0", " ")
    decomposed = unicodedata.normalize("NFKD", raw)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


def slot_key(text: object) -> str:
    """Stable key for a skill/domain/language slot: alnum plus '+' and '#'."""
    return re.sub(r"[^0-9a-z+#぀-ヿ一-鿿]+", "", fold(text))


# ====================================================================
# Intent model
# ====================================================================

@dataclass(frozen=True)
class Intent:
    name: str
    slot: str = ""
    unit: str = ""
    qualifiers: tuple[str, ...] = ()
    scale: int = 0

    @property
    def memory_key(self) -> str | None:
        """Canonical fact key that a HITL answer for this intent teaches."""
        key = slot_key(self.slot)
        if self.name == "skill_years" and key:
            return f"experience.years.{key}"
        if self.name == "skill_rating" and key:
            return f"skill_rating.{key}.scale_{self.scale or 10}"
        if self.name == "language_level" and key:
            return f"language.{key}.level"
        if self.name == "language_rating" and key:
            return f"language.{key}.scale_{self.scale or 10}"
        return None


@dataclass(frozen=True)
class IntentAnswer:
    answer: str
    intent: Intent
    fact_key: str
    reason: str


# ====================================================================
# Vocabulary
# ====================================================================

# Slots that mean "all professional experience" rather than one skill.
GENERIC_EXPERIENCE_SLOTS = {
    "", "work", "professional", "professional work", "engineering", "full-time", "full time",
    "software engineering", "software development", "professional software development",
    "development", "coding", "development/coding", "programming", "software",
    "information technology", "it", "technical", "paid technical", "industry",
    "total", "overall", "softwareentwicklung", "programmieren", "programmierung",
    "developpement", "developpement logiciel", "desarrollo de software", "sviluppo software",
}

# Phrasings that make the slot a judgement call, not a fact.
_RELEVANCE = re.compile(r"\b(relevant|direct experience|for this (position|role|job)|similar role)\b")

_EXCLUDING_INTERNSHIPS = re.compile(
    r"(exclud\w*[^.?]{0,20}intern|do not include[^.?]{0,15}intern|not includ\w*[^.?]{0,15}intern"
    r"|without[^.?]{0,10}intern|ohne praktik|hors stage|sin practicas)"
)

SKILL_ALIASES = {
    "node": "nodejs", "nodejs": "nodejs", "node js": "nodejs",
    "react": "react", "reactjs": "react", "react js": "react",
    "golang": "go", "go": "go", "go lang": "go",
    "js": "javascript", "ecmascript": "javascript",
    "ts": "typescript",
    "postgres": "postgresql", "postgre sql": "postgresql",
    "cpp": "c++", "c plus plus": "c++",
    "nextjs": "nextjs", "next": "nextjs",
    "k8s": "kubernetes",
    "mongo": "mongodb",
    "py": "python", "python3": "python",
    "dsa": "datastructuresandalgorithms",
    "data structures and algorithm": "datastructuresandalgorithms",
    "data structure and algorithms": "datastructuresandalgorithms",
    "data structures & algorithms": "datastructuresandalgorithms",
}

LANGUAGES: dict[str, tuple[str, ...]] = {
    "english": ("english", "englisch", "anglais", "ingles", "inglese", "engels", "angielski", "英語", "英语"),
    "german": ("german", "deutsch", "allemand", "aleman", "tedesco", "duits", "niemiecki", "ドイツ語", "德语"),
    "french": ("french", "franzosisch", "francais", "frances", "francese", "frans", "francuski", "フランス語", "法语"),
    "spanish": ("spanish", "spanisch", "espagnol", "espanol", "castellano", "spagnolo", "spaans", "hiszpanski"),
    "italian": ("italian", "italienisch", "italien", "italiano", "italiaans", "wloski"),
    "dutch": ("dutch", "niederlandisch", "neerlandais", "nederlands", "olandese", "holenderski"),
    "portuguese": ("portuguese", "portugiesisch", "portugais", "portugues", "portoghese"),
    "japanese": ("japanese", "japanisch", "japonais", "japones", "giapponese", "日本語"),
    "chinese": ("chinese", "mandarin", "chinesisch", "chinois", "chino", "cinese", "中文", "普通话", "汉语"),
    "hindi": ("hindi",),
    "tamil": ("tamil",),
    "polish": ("polish", "polnisch", "polonais", "polaco", "polacco", "polski"),
    "arabic": ("arabic", "arabisch", "arabe", "arabo"),
    "korean": ("korean", "koreanisch", "coreen", "coreano", "한국어"),
}

_LANGUAGE_LEVEL_WORDS = re.compile(
    r"(proficien|level|niveau|nivel|grado di conoscenza|conoscenza|beherrsch|kenntnis|fluen"
    r"|how well|how comfortable|comfortable are you|speak|spoken|sprechen|parlez|hablas|parli"
    r"|レベル|程度|水平|znajomosc)"
)

_EMAIL = re.compile(r"(e-?mail|courriel|correo|mailadres|posta elettronica|邮箱|电子邮件|メール|이메일)")

_SALARY = re.compile(
    r"\b(c?ctc|salary|salaries|compensation|package|pay|remuneration|stipend|wage|hourly rate|day rate"
    r"|gehalt|bruttojahresgehalt|gehaltsvorstellung|salaire|remuneration|salario|salarial"
    r"|retribuzione|stipendio|wynagrodzenie)\b"
)
_NON_ENGLISH_SALARY = re.compile(
    r"(gehalt|salaire|remuneration|salario|salarial|retribuzione|stipendio|wynagrodzenie|salaris|loon|"
    r"pretension|vergutung|vergütung|薪|給与|年収)"
)
_EXPECTED = re.compile(
    r"(expect|desired|desire|requirement|require|looking for|pretension|erwart|vorstellung"
    r"|attente|souhait|aspettativ|deseado|oczekiwan)"
)
_CURRENT = re.compile(r"\b(c?ctc|current|present|last drawn|last|previous|aktuell|actuel|actual|attuale)\b")
_FOREIGN_CURRENCY = re.compile(
    r"(\beur\b|euro|€|\busd\b|\$|dollar|\bgbp\b|£|pound|\baud\b|\bcad\b|\bchf\b|\bsgd\b|\baed\b"
    r"|superannuation|local currency)"
)
_HOURLY = re.compile(r"(hour|hourly|per hr|/hr|stunde|stundensatz|horaire|por hora|day rate|daily rate)")
_INR_HINT = re.compile(r"(\bctc\b|\bcctc\b|\blpa\b|lakh|\blac\b|\blacs\b|\binr\b|₹|rupee|\brs\.?\b)")
_LPA_UNIT = re.compile(r"(\blpa\b|lakh|\blac\b|\blacs\b|lakhs per annum)")
_FULL_INR_UNIT = re.compile(r"(full numeric|numeric value|e\.g\.? ?\d{1,3}(,\d{2,3})+|in inr|in rupees|absolute)")

_NOTICE = re.compile(
    r"(notice period|notice|kundigungsfrist|preavis|preaviso|periodo di preavviso|okres wypowiedzenia"
    r"|how soon|join us|can you join|to join|joining|in how many days)"
)
_START = re.compile(
    r"(start date|startdatum|start working|available to start|availability to start|when (can|could|would) you start"
    r"|earliest start|fruhestmoglich|zur verfugung|date de debut|disponibilite|fecha de inicio|data di inizio"
    r"|when are you available|able to start|can you start|could you start)"
)

_RATING = re.compile(
    r"(scale of|on a scale|scale \(|rate (yourself|your)|rating|out of (5|10)\b|\b1 ?(to|-) ?(5|10)\b|/ ?10\b"
    r"|\bechelle\b|\bskala\b|\bescala\b|\bscala\b)"
)

_YEARS = re.compile(
    r"(\byears?\b|\byrs?\b|\bjahre?n?\b|\bannees?\b|\bans\b|\banos\b|\banni\b|\bjaar\b|\bjaren\b|\blat\b"
    r"|depuis combien|how many years|how long have you|多少年|几年|何年)"
)
_MONTHS = re.compile(r"\b(months?|monate?n?|mois|meses|mesi)\b")

_TRAILING_NOISE = re.compile(
    r"(\s*\((mandatory|required|optional|programming language|programmiersprache|langage de programmation"
    r"|lenguaje de programacion|linguaggio di programmazione)\))+"
)
_SLOT_STOP = re.compile(
    r"\b(do you (currently )?have|you (currently )?have|have you got|you are having|are you having"
    r"|do you currently|currently have|currently|haben sie|hast du|bringen sie mit|avez-vous|tienes|hai)\b.*$"
)
_SLOT_PREFIX = re.compile(
    r"^(hands[- ]on|full[- ]time|professional|paid|solid|direct|project|practical|commercial|industry|work|working"
    r"|total|overall|relevant)\s+"
)
_ROLE_SUFFIX = re.compile(r"\s+(developer|engineer|programmer|specialist|consultant|developpeur|entwickler)$")


_PREFIX_ONLY = {
    "hands-on", "hands on", "professional", "paid", "solid", "direct", "project", "practical",
    "commercial", "work", "working", "total", "overall", "relevant",
    "full-time", "full time", "fulltime", "part-time",
}


def _clean_slot(raw: str) -> str:
    slot = fold(raw)
    slot = _TRAILING_NOISE.sub("", slot)
    slot = re.sub(r"\([^)]*\)?", "", slot)
    slot = _SLOT_STOP.sub("", slot)
    slot = slot.strip(" ?.:;!,-\"'")
    for _ in range(3):
        slot = _SLOT_PREFIX.sub("", slot)
    slot = _ROLE_SUFFIX.sub("", slot)
    slot = re.sub(r"^(a|an|the)\s+", "", slot)
    slot = re.sub(r"\s+experience$", "", slot)
    return slot.strip(" ?.:;!,-\"'")


# Ordered: the first matching pattern wins.
_SLOT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bmit\s*:\s*(?P<s>.+)$"),                                    # DE "... mit: java"
    re.compile(r"\butilisez[- ]vous\s+(?P<s>.+)$"),                           # FR
    re.compile(r"\b(?:tienes|tiene|tenes) con\s+(?P<s>.+)$"),                 # ES
    re.compile(r"\bhai con\s+(?P<s>.+)$"),                                    # IT
    re.compile(r"\b(?:tem|tens|possui) com\s+(?P<s>.+)$"),                     # PT
    re.compile(r"\bheb (?:je|u) met\s+(?P<s>.+)$"),                            # NL
    re.compile(r"(?:多少年|几年|何年)的?(?P<s>.+?)(?:经验|經驗|経験)"),            # ZH/JA
    re.compile(r"\bnarzedzi(?:em|a)\s+(?P<s>.+)$"),                           # PL
    re.compile(r"\b(?:worked|working|work) (?:with|on|in)\s+(?P<s>.+)$"),       # "years have you worked with aws"
    re.compile(r"\bworking as (?:an? )?(?P<s>.+)$"),                          # "working as golang developer"
    re.compile(r"\bas an? (?P<s>.+)$"),                                       # "exp you are having as a X"
    re.compile(r"\b(?:years?|yrs?) of (?P<s>.+?) (?:experience|exp|eperience)\b(?! (?:in|with)\b)"),
    re.compile(r"\b(?:experience|exp|eperience|erfahrung|experiencia|esperienza|ervaring)\b.*?\b(?:with|in|on|using|mit|con|avec|met)\s+(?P<s>.+)$"),
)


def _language_in(text: str) -> str | None:
    for language, names in LANGUAGES.items():
        for name in names:
            if re.search(rf"(?<![a-z]){re.escape(name)}(?![a-z])", text):
                return language
    return None


def _scale_in(text: str) -> int:
    match = re.search(r"(?:out of|scale of|1 ?(?:to|-|a|bis) ?|/ ?)(5|10)\b", text) or re.search(r"\bof (5|10)\b", text)
    return int(match.group(1)) if match else 0


_REFERRAL = re.compile(
    r"(how did you (hear|learn|find out|come to know|come across|get to know)|where did you (hear|find|see|learn)"
    r"|how (did you|have you) (find|found|discover)|source of (this )?(application|job|candidature)"
    r"|referral source|how were you referred|wie sind sie auf|comment avez-vous)"
)
_SPONSORSHIP = re.compile(r"(sponsor|h-?1b|visa (support|transfer|status)|work visa|employment visa)")
_WORK_AUTH = re.compile(
    r"(authori[sz]ed to work|authori[sz]ation to work|work authori[sz]ation|eligible to work|legally (able|allowed|permitted|entitled) to work"
    r"|right to work|permission to work|work permit|allowed to work|employment eligibility|can you legally work)"
)
_WILLING = re.compile(
    r"^(are|r) you (comfortable|willing|open|ok|okay|fine|able|ready|happy|flexible|available|agreeable|keen|interested|prepared)\b"
    r"|^would you be (comfortable|willing|open|ok|okay|fine|able|ready|happy|flexible)\b"
    r"|^(do|will|would) you (agree|accept|consent)\b|^can you (commute|relocate|work (in|from|on|night|rotational|weekend)|join|travel|attend|reliably commute)\b"
    r"|^(is|are) (working|work|relocating|commuting|a .{0,30}(bond|agreement|shift)).{0,40}(ok|okay|fine|acceptable)\b"
)
# Yes/no questions that state a fact about the candidate are never
# answered by willingness, nor ones that accept bad terms.
_NOT_WILLINGNESS = re.compile(
    r"(authori[sz]|sponsor|visa|citizen|clearance|legally|permit|degree|bachelor|master|diploma|certif|licen[cs]"
    r"|years? (of|in|with|working)|experience|worked|proficien|fluent|criminal|convicted|disabilit|veteran|gender|race|ethnic"
    r"|unpaid|without (pay|salary|stipend)|commission|deposit|fee\b|pay (a|the|for)|stipend"
    r"|salary|ctc|compensation|package|lpa|\d+\s*(k|lakh|lac|inr|usd|\$))"
)
_PROFESSIONAL = re.compile(
    r"\b(work|working|professional|industry|industrial|employment|employed|paid|full[- ]?time|corporate|job"
    r"|company|post[- ]?graduation|commercial|relevant work)\b"
)
_LAST_DRAWN = re.compile(r"\b(last drawn|last|previous|prior|most recent|former)\b")
_MONTHLY = re.compile(r"\b(monthly|per month|a month|/ ?month|pm)\b")


def _country_in(text: str) -> str | None:
    """Country a question names (``authorized to work in the UK?``)."""
    try:
        from apps.applications.job_policy import job_country
    except Exception:
        return None
    match = re.search(r"\b(?:in|for|within|to) (?:the )?([a-z][a-z .]{1,30}?)(?:\?|$|,| without| and| for| now| at)", text)
    if not match:
        return None
    country = job_country(match.group(1))
    return country if country not in (None, "other") else None


# ====================================================================
# Classification
# ====================================================================

def classify(question: str, kind: str = "", options: Iterable[str] = ()) -> Intent | None:
    """Return the intent of a screening question, or None when unsure."""
    text = fold(question)
    if not text:
        return None
    kind = str(kind or "").lower()

    # Hourly/day rates: currency and basis are never in the profile.
    if _HOURLY.search(text) and re.search(r"(rate|salary|pay|wage|compensation|satz|tarif)", text):
        return None

    # Compound questions ("expected rate ... and how soon can you start")
    # cannot be answered with one fact.
    if _SALARY.search(text) and (_START.search(text) or _NOTICE.search(text)) and " and " in text:
        return None

    # ---------------- language ----------------
    language = _language_in(text)
    if language and "programming language" not in text and (
        _LANGUAGE_LEVEL_WORDS.search(text) or _RATING.search(text) or re.search(r"\brate your\b", text)
    ):
        if _RATING.search(text) and _scale_in(text):
            return Intent("language_rating", slot=language, scale=_scale_in(text))
        return Intent("language_level", slot=language)

    # ---------------- email ----------------
    if _EMAIL.search(text) and len(text) <= 60 and kind not in {"checkbox", "radio"} and not re.search(
        r"(consent|newsletter|marketing|subscribe|opt)", text
    ):
        return Intent("email")

    # ---------------- nationality ----------------
    if re.search(r"(nationalit|citizenship|staatsburgerschaft|staatsangehorigkeit|nacionalidad|cittadinanza)", text) and not re.search(
        r"(sponsor|visa|permit|authori[sz])", text
    ):
        return Intent("nationality")

    # ---------------- how did you hear ----------------
    if _REFERRAL.search(text):
        return Intent("referral_source")

    # ---------------- sponsorship / work authorisation ----------------
    if _SPONSORSHIP.search(text) and re.search(
        r"without (the need for |needing |requiring |any )?(visa |employer |company )?sponsorship|no sponsorship", text
    ):
        # "able to work in the US without sponsorship?" asks about authorisation.
        return Intent("work_authorization", slot=_country_in(text) or "")
    if _SPONSORSHIP.search(text) and not re.search(r"(sponsor(ed|ing)? (event|program)|company sponsor)", text):
        return Intent("sponsorship", slot=_country_in(text) or "")
    if _WORK_AUTH.search(text):
        return Intent("work_authorization", slot=_country_in(text) or "")

    # ---------------- compensation ----------------
    if _SALARY.search(text) and kind in _CHOICE_KINDS and _WILLING.search(text):
        return None  # "are you ok with 4 LPA?" is a decision for the human
    if _SALARY.search(text):
        if re.search(r"stipend", text):
            return None
        if _HOURLY.search(text) or _FOREIGN_CURRENCY.search(text):
            return None
        last_drawn = bool(_LAST_DRAWN.search(text)) and not _EXPECTED.search(text)
        if last_drawn and not re.search(r"\b(fixed|base salary|basic salary|in[- ]hand|take[- ]home)\b", text):
            unit = "monthly" if _MONTHLY.search(text) else (
                "lpa" if _LPA_UNIT.search(text) else ("inr" if _FULL_INR_UNIT.search(text) else ""))
            if not (_HOURLY.search(text) or _FOREIGN_CURRENCY.search(text)):
                return Intent("last_drawn", unit=unit)
        if re.search(r"\b(fixed|base salary|basic salary|in[- ]hand|take[- ]home|monthly|per month)\b", text):
            return None
        if _NON_ENGLISH_SALARY.search(text) and not _INR_HINT.search(text):
            return None
        if re.search(r"[^\x00-\x7f]", str(question)) and not _INR_HINT.search(text):
            # Non-English salary questions: currency unknown, do not guess INR.
            return None
        if re.search(r"(wie hoch|quelle|cual|quale|jakie)", text) and not _INR_HINT.search(text):
            return None
        unit = "lpa" if _LPA_UNIT.search(text) else ("inr" if _FULL_INR_UNIT.search(text) else "")
        if _EXPECTED.search(text):
            return Intent("expected_ctc", unit=unit)
        if _CURRENT.search(text) or re.search(r"\bc?ctc\b", text):
            return Intent("current_ctc", unit=unit)
        return None

    # ---------------- rating of a skill ----------------
    if _RATING.search(text):
        skills_match = re.search(r"(?:rate|are|is) your (?P<s>.+?) (?:skills?|expertise|knowledge)\b", text)
        expertise_match = re.search(r"(?:expertise|proficiency|knowledge|skills?) in (?P<s>[^?]+)", text)
        last_in = text.rfind(" in ")
        tail = text[last_in + 4:] if last_in >= 0 else ""
        tail = re.sub(r"\s+(on a scale|out of).*$", "", tail)
        raw_slot = (
            expertise_match.group("s") if expertise_match
            else skills_match.group("s") if skills_match
            else tail
        )
        raw_slot = re.sub(r"\s+(on a scale|out of|from \d).*$", "", raw_slot or "")
        slot = _clean_slot(raw_slot)
        slot = re.sub(r"^(a )?scale of \d+\s*(to \d+)?\s*(in)?\s*", "", slot).strip()
        if slot and not re.search(r"\d", slot) and len(slot) <= 60:
            return Intent("skill_rating", slot=slot, scale=_scale_in(text) or 10)
        return None

    # ---------------- willingness (yes/no) ----------------
    if kind in _CHOICE_KINDS | {"checkbox"} and _WILLING.search(text) and not _NOT_WILLINGNESS.search(text):
        return Intent("willingness")

    # ---------------- years of experience ----------------
    if _YEARS.search(text) and not _MONTHS.search(text):
        if not re.search(r"(experience|exp\b|eperience|erfahrung|experiencia|experiencia|esperienza|ervaring|utilisez|posługujesz|poslugujesz|hands[- ]on|worked|working|经验|經驗|経験)", text):
            return None
        if _RELEVANCE.search(text):
            return None
        # "years of experience building/developing X" describes an activity,
        # not a skill fact; answering total years here would overclaim.
        if re.search(
            r"(experience|exp)\b[^?]{0,30}?\b(building|developing|designing|design and|deploying|leading"
            r"|managing|creating|implementing|delivering|shipping)\b",
            text,
        ):
            return None
        qualifiers: tuple[str, ...] = ()
        if _EXCLUDING_INTERNSHIPS.search(text) or "freelance" in text and "exclud" in text:
            qualifiers = ("excluding_internships",)
        # First pattern that yields a *specific* slot wins; prefix-only or
        # generic slots ("hands-on", "work") fall through to later patterns.
        slot = ""
        slot_text = re.sub(r"\s*\((?:in )?(?:years?|yrs?|jahren?|annees|anos|anni)\)", "", text)
        for pattern in _SLOT_PATTERNS:
            found = pattern.search(slot_text)
            if not found:
                continue
            candidate = _clean_slot(found.group("s"))
            if candidate in _PREFIX_ONLY or candidate in GENERIC_EXPERIENCE_SLOTS:
                continue
            slot = candidate
            break
        # Narrative / action phrasings are not a single skill.
        if re.match(r"^(building|developing|designing|design and|deploying|leading|managing)\b", slot):
            return None
        if slot in GENERIC_EXPERIENCE_SLOTS or re.fullmatch(r"(total |overall )?(years of )?experience", slot):
            return Intent("total_years", qualifiers=qualifiers)
        if len(slot) > 70 or len(slot.split()) > 8:
            return None
        return Intent("skill_years", slot=slot, qualifiers=qualifiers)

    # ---------------- availability ----------------
    if re.search(r"(last working day|letzter arbeitstag|dernier jour)", text):
        return None
    if _START.search(text):
        # "can you start immediately AND work 40 hours..." is a yes/no
        # commitment, not a start-date fact.
        if re.search(r"\b(and|und|et|y|e) (work|commit|attend|relocate|travel)|hours per week|without", text):
            return None
        return Intent("start_date", unit="date" if kind == "date" else "")
    if _NOTICE.search(text):
        days = bool(re.search(r"\b(days?|tage|jours|dias|giorni)\b", text)) or kind == "number"
        return Intent("notice_days" if days else "start_date", unit="days" if days else "")

    return None


# ====================================================================
# Fact access helpers
# ====================================================================

def _to_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:[.,]\d+)?", str(value))
    if not match:
        return None
    try:
        return float(match.group(0).replace(",", "."))
    except ValueError:
        return None


def _format_number(value: float, *, integer: bool) -> str:
    if integer:
        return str(int(math.floor(value + 1e-9)))
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _first(lookup: Lookup, keys: Iterable[str]) -> tuple[Any, str] | tuple[None, str]:
    for key in keys:
        try:
            value = lookup(key)
        except Exception:
            value = None
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        return value, key
    return None, ""


def _skill_years_from_map(years_map: Any, slot: str) -> tuple[float | None, str]:
    if not isinstance(years_map, dict):
        return None, ""
    wanted = slot_key(SKILL_ALIASES.get(fold(slot), slot))
    for name, years in years_map.items():
        name_key = slot_key(SKILL_ALIASES.get(fold(name), name))
        if name_key == wanted:
            number = _to_number(years)
            if number is not None:
                return number, str(name)
    return None, ""


# ====================================================================
# Option matching
# ====================================================================

def _option_range(label: str) -> tuple[float, float] | None:
    text = fold(label)
    if re.search(r"\b(none|no experience|never|keine|aucune|ninguna|nessuna)\b", text):
        return (0.0, 0.0)
    numbers = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)]
    if not numbers:
        return None
    if re.search(r"(less than|under|below|fewer than|<|up to|weniger als|moins de|menos de)", text):
        return (float("-inf"), numbers[0] - (0 if "up to" in text else 1e-9))
    if re.search(r"(\+|more than|over|above|at least|or more|plus|mehr als|plus de|mas de)", text):
        return (numbers[0] + (1e-9 if re.search(r"(more than|over|above|mehr als|plus de|mas de)", text) else 0), float("inf"))
    if len(numbers) >= 2:
        return (numbers[0], numbers[1])
    return (numbers[0], numbers[0])


def choose_numeric_option(value: float, options: list[str]) -> str | None:
    """Pick the option whose numeric range contains ``value``."""
    ranges = [(label, _option_range(label)) for label in options]
    ranges = [(label, bounds) for label, bounds in ranges if bounds is not None]
    # Half-open first: "1-3" and "3-5" both contain 3, and forms mean >=3.
    for half_open in (True, False):
        best: tuple[float, str] | None = None
        for label, (low, high) in ranges:
            inside = (low - 1e-9 <= value < high - 1e-9) if half_open and high > low else (
                low - 1e-9 <= value <= high + 1e-9)
            if inside:
                width = high - low
                if best is None or width < best[0]:
                    best = (width, label)
        if best:
            return best[1]
    return None


_LEVEL_RANKS = (
    (5, r"(native|mother tongue|muttersprach|langue maternelle|nativo|madrelingua|bilingual|bilingue|c2)"),
    (4, r"(fluent|fliessend|courant|fluido|advanced|full professional|verhandlungssicher|c1)"),
    (3, r"(professional working|professional|upper intermediate|b2|good|gut|bon|bueno|buono)"),
    (2, r"(intermediate|conversational|limited working|b1|mittel|intermediaire|intermedio)"),
    (1, r"(basic|beginner|elementary|a1|a2|grundkenntnisse|debutant|basico|principiante|elementare)"),
    (0, r"(none|no knowledge|keine|aucune|ninguno|nessuna|not at all)"),
)


def level_rank(text: str) -> int | None:
    folded = fold(text)
    for rank, pattern in _LEVEL_RANKS:
        if re.search(pattern, folded):
            return rank
    return None


def choose_level_option(level_text: str, options: list[str]) -> str | None:
    wanted = level_rank(level_text)
    if wanted is None:
        return None
    ranked = [(level_rank(label), label) for label in options]
    ranked = [(rank, label) for rank, label in ranked if rank is not None]
    if not ranked:
        return None
    rank, label = min(ranked, key=lambda item: (abs(item[0] - wanted), -item[0]))
    return label if abs(rank - wanted) <= 1 else None


# ====================================================================
# Resolution
# ====================================================================

_NUMERIC_KINDS = {"number"}
_CHOICE_KINDS = {"select", "radio", "combobox"}


def _years_answer(years: float, kind: str, options: list[str], text: str) -> str | None:
    if kind in _CHOICE_KINDS and options:
        return choose_numeric_option(years, options)
    if kind in _CHOICE_KINDS:
        return None
    # LinkedIn's new screening inputs are plain text that often reject
    # decimals ("Enter a whole number"). A floored whole number is valid
    # everywhere and never overstates; keep decimals only when asked.
    wants_decimal = bool(re.search(r"\bdecimal\b|e\.g\.?\s*\d+\.\d", text or "", re.I))
    integer = kind in _NUMERIC_KINDS or not wants_decimal
    if integer and 0 < years < 1:
        years = 1.0  # operator rule: half a year is answered as 1 when a whole number is required
    return _format_number(years, integer=integer)


def _yes_no(yes: bool, kind: str, options: list[str]) -> str | None:
    if kind == "checkbox":
        return "true" if yes else None
    if kind in _CHOICE_KINDS and options:
        want = r"^(yes|y|ja|oui|si|sí|true)\b" if yes else r"^(no|n|nein|non|false)\b"
        for option in options:
            if re.match(want, fold(option)):
                return option
        return None
    return "Yes" if yes else "No"


def resolve(
    question: str,
    *,
    kind: str = "",
    options: Iterable[str] = (),
    lookup: Lookup,
    intent: Intent | None = None,
) -> IntentAnswer | None:
    """Answer ``question`` from facts via ``lookup(key)``, or return None."""
    option_list = [str(o) for o in options if str(o or "").strip()]
    kind = str(kind or "").lower()
    intent = intent or classify(question, kind, option_list)
    if intent is None:
        return None
    text = fold(question)

    def done(answer: str | None, key: str, reason: str) -> IntentAnswer | None:
        if answer is None or not str(answer).strip():
            return None
        return IntentAnswer(str(answer).strip(), intent, key, reason)

    if intent.name == "email":
        value, key = _first(lookup, ("contact.email", "email"))
        return done(value, key, "email fact")

    if intent.name == "nationality":
        value, key = _first(lookup, ("location.nationality", "location.citizenship", "nationality", "citizenship"))
        if value is not None and kind in _CHOICE_KINDS and option_list:
            matches = [o for o in option_list if slot_key(o) == slot_key(value) or slot_key(value) in slot_key(o)]
            value = matches[0] if matches else None
        return done(value, key, "nationality fact")

    if intent.name == "total_years":
        # Professional (paid, employed) experience and all development
        # experience (student and freelance work included) are separate
        # facts; the wording decides which one the question asks for.
        if intent.qualifiers:
            keys: tuple[str, ...] = ("experience.total_years_excluding_internships",)
        elif _PROFESSIONAL.search(text):
            keys = ("experience.total_years", "experience_years")
        else:
            keys = ("experience.developer_years", "experience.total_years", "experience_years")
        value, key = _first(lookup, keys)
        years = _to_number(value)
        if years is None:
            return None
        return done(_years_answer(years, kind, option_list, text), key, "total experience fact")

    if intent.name == "skill_years":
        if intent.qualifiers:
            return None
        memory = intent.memory_key
        if memory:
            value, key = _first(lookup, (memory,))
            years = _to_number(value)
            if years is not None:
                return done(_years_answer(years, kind, option_list, text), key, "learned skill-years answer")
        for map_key in ("skills.experience_years", "skill_experience_years"):
            try:
                years_map = lookup(map_key)
            except Exception:
                years_map = None
            years, name = _skill_years_from_map(years_map, intent.slot)
            if years is not None:
                return done(_years_answer(years, kind, option_list, text), f"{map_key}[{name}]", "skill-years fact")
        # Explicit "I do not have this skill" fact -> 0 years is truthful.
        canonical = SKILL_ALIASES.get(fold(intent.slot), fold(intent.slot))
        candidates = {canonical, intent.slot, canonical.replace("nodejs", "node.js").replace("nextjs", "next.js")}
        if canonical == "react":
            candidates.add("react.js")
        for name in candidates:
            try:
                has = lookup(f"skill.{name}")
            except Exception:
                has = None
            if has is False or (isinstance(has, str) and fold(has) in {"false", "no"}):
                return done(_years_answer(0.0, kind, option_list, text), f"skill.{name}", "skill marked absent: 0 years")
        return None

    if intent.name == "last_drawn":
        value, key = _first(lookup, ("compensation.last_drawn_monthly_inr",))
        monthly = _to_number(value)
        if monthly is None or monthly < 0:
            return None
        if intent.unit == "monthly":
            return done(str(int(round(monthly))), key, "last drawn monthly pay fact")
        if kind in _CHOICE_KINDS:
            return None
        lakhs = monthly * 12 / 100000.0
        if intent.unit == "inr":
            return done(str(int(round(monthly * 12))), key, "last drawn pay fact (annualised)")
        if kind in _NUMERIC_KINDS or intent.unit == "lpa":
            return done(_format_number(lakhs, integer=False), key, "last drawn pay fact (annualised, LPA)")
        return done(f"{_format_number(lakhs, integer=False)} LPA", key, "last drawn pay fact (annualised)")

    if intent.name == "expected_ctc" and kind not in _NUMERIC_KINDS | _CHOICE_KINDS and not intent.unit:
        # Free text: do not anchor the negotiation with a number.
        value, key = _first(lookup, ("compensation.expected_ctc_text",))
        if value is not None:
            return done(value, key, "expected CTC text fact")

    if intent.name in {"current_ctc", "expected_ctc"}:
        prefix = "current" if intent.name == "current_ctc" else "expected"
        value, key = _first(lookup, (f"compensation.{prefix}_ctc",))
        amount = _to_number(value)
        if amount is None or amount < 0 or (amount == 0 and prefix == "expected"):
            return None
        if amount == 0:
            if kind in _CHOICE_KINDS:
                return None
            return done("0", key, "current CTC fact (not employed)")
        lakhs = amount if amount < 1000 else amount / 100000.0
        unit = intent.unit
        if unit == "inr":
            answer = str(int(round(lakhs * 100000)))
        elif kind in _NUMERIC_KINDS or unit == "lpa":
            answer = _format_number(lakhs, integer=False)
        elif kind in _CHOICE_KINDS:
            return None
        else:
            answer = f"{_format_number(lakhs, integer=False)} LPA"
        return done(answer, key, f"{prefix} CTC fact (stored in LPA)")

    if intent.name == "notice_days":
        value, key = _first(lookup, ("availability.notice_period_days", "notice_period_days"))
        days = _to_number(value)
        if days is None:
            return None
        if kind in _CHOICE_KINDS and option_list:
            immediate = [o for o in option_list if re.search(r"(immediate|sofort|0 days|none|right away)", fold(o))]
            if days == 0 and immediate:
                return done(immediate[0], key, "notice period fact")
            return done(choose_numeric_option(days, option_list), key, "notice period fact")
        return done(_format_number(days, integer=True), key, "notice period fact")

    if intent.name == "start_date":
        if kind == "date":
            return None
        value, key = _first(lookup, ("start_date", "availability.earliest_start", "expected_joining_date"))
        if value is not None and kind not in _CHOICE_KINDS:
            return done(value, key, "start-date fact")
        value, key = _first(lookup, ("availability.notice_period_days", "notice_period_days"))
        days = _to_number(value)
        if days is None:
            return None
        if kind in _CHOICE_KINDS and option_list:
            immediate = [o for o in option_list if re.search(r"(immediate|sofort|right away|asap)", fold(o))]
            if days == 0 and immediate:
                return done(immediate[0], key, "notice period fact")
            if days == 0 and _yes_no(True, kind, option_list):
                return done(_yes_no(True, kind, option_list), key, "available immediately")
            return done(choose_numeric_option(days, option_list), key, "notice period fact")
        return done("Immediately" if days == 0 else f"{int(days)} days notice", key, "notice period fact")

    if intent.name == "referral_source":
        board, key = _first(lookup, ("job.board",))
        if board is None:
            return None
        if kind in _CHOICE_KINDS and option_list:
            exact = [o for o in option_list if fold(board) in fold(o)]
            generic = [o for o in option_list if re.search(r"(job (board|portal|site)|online|social media|internet|website)", fold(o))]
            other = [o for o in option_list if re.fullmatch(r"others?", fold(o))]
            pick = (exact or generic or other or [None])[0]
            return done(pick, key, "board the application is made on")
        return done(str(board), key, "board the application is made on")

    if intent.name in {"sponsorship", "work_authorization"}:
        country = intent.slot or None
        key = "question country"
        if country is None:
            country, key = _first(lookup, ("job.country",))
        if not country:
            return None
        home, _ = _first(lookup, ("location.current_country",))
        home_country = "India" if home is None or "india" in fold(home) else str(home)
        at_home = fold(country) == fold(home_country)
        if intent.name == "sponsorship":
            yes = not at_home
            reason = "sponsorship needed outside the home country" if yes else "no sponsorship needed at home"
        else:
            yes = at_home
            reason = "authorised to work only in the home country"
        return done(_yes_no(yes, kind, option_list), key, reason)

    if intent.name == "willingness":
        return done(_yes_no(True, kind, option_list), "operator rule", "willing (operator default: yes)")

    if intent.name == "language_level":
        level, key = _first(lookup, (intent.memory_key or "",))
        if level is None:
            try:
                spoken = lookup("languages.spoken")
            except Exception:
                spoken = None
            for entry in spoken or []:
                if isinstance(entry, dict) and _language_in(fold(entry.get("language", ""))) == intent.slot:
                    level, key = entry.get("proficiency"), "languages.spoken"
                    break
        if level is None and intent.slot == "english":
            level, key = _first(lookup, ("what_is_your_level_of_proficiency_in_english",))
        if level is None:
            return None
        if kind in _CHOICE_KINDS and option_list:
            return done(choose_level_option(str(level), option_list), key, "language level fact")
        return done(level, key, "language level fact")

    if intent.name in {"skill_rating", "language_rating"}:
        scale = intent.scale or 10
        stored = None
        key = ""
        slot = slot_key(SKILL_ALIASES.get(fold(intent.slot), intent.slot))
        base = "skill_rating" if intent.name == "skill_rating" else "language"
        for source_scale in (scale, 10, 5):
            stored, key = _first(lookup, (f"{base}.{slot}.scale_{source_scale}",))
            number = _to_number(stored)
            if number is not None:
                converted = number if source_scale == scale else number * scale / source_scale
                converted = max(1.0, min(float(scale), converted))
                if kind in _CHOICE_KINDS and option_list:
                    return done(choose_numeric_option(round(converted), option_list), key, "self-rating fact")
                return done(str(int(round(converted))), key, "self-rating fact")
        return None

    return None


# ====================================================================
# Precedence over the legacy alias resolver
# ====================================================================

# Intents whose answer depends on unit/format handling the legacy alias
# layer does not do ("in lakhs", "full numeric values"), so the intent
# layer must answer first.
FORMAT_SENSITIVE_INTENTS = {
    "current_ctc", "expected_ctc", "last_drawn", "total_years", "referral_source", "sponsorship",
    "work_authorization", "willingness",
}


def human_only_reason(question: str, kind: str = "") -> str | None:
    """Why no automatic layer may answer this question, or None.

    Used to stop the legacy alias resolver from filling a value that the
    question's qualifier makes untrue: an INR CTC for a EUR/USD/AUD or
    hourly question, total years for "excluding internships", total CTC
    for "fixed salary only", a salary for a stipend question.
    """
    text = fold(question)
    intent = classify(question, kind)
    if intent is not None and intent.qualifiers:
        return "qualifier not covered by stored facts: " + ",".join(intent.qualifiers)
    salary_like = bool(_SALARY.search(text)) or bool(
        _HOURLY.search(text) and re.search(r"(rate|salary|pay|wage|compensation|satz|tarif)", text)
    )
    if salary_like and intent is None:
        return "compensation currency/basis not in profile"
    return None

