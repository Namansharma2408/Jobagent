"""Deterministic job-description skill extraction and candidate fit scoring.

Used by the resume tailoring path (``latex_tailor``) to decide whether a
job is worth a tailored resume and what to put first. No LLM, no network:
the existing ``jd_extractor`` blocked for up to 120 s on an Ollama call and
still found only 2 required skills in a 2.6 kB posting.

Skills are matched against a curated alias lexicon plus any skill names
found in the applicant's own resume, with word boundaries (so "Java" never
matches "JavaScript" and "Go" only matches "Golang"/"Go (lang)").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

# canonical -> aliases (lowercase). The canonical name is what reports show.
SKILL_LEXICON: dict[str, tuple[str, ...]] = {
    "Python": ("python",), "Java": ("java",), "JavaScript": ("javascript", "ecmascript", "js"),
    "TypeScript": ("typescript",), "C++": ("c++", "cpp"), "C#": ("c#", ".net", "dotnet", "asp.net"),
    "Golang": ("golang", "go lang"), "Rust": ("rust",), "Ruby": ("ruby", "rails", "ruby on rails"), "PHP": ("php", "laravel"),
    "Kotlin": ("kotlin",), "Swift": ("swift",), "Scala": ("scala",), "SQL": ("sql",), "Bash": ("bash", "shell scripting"),
    "React": ("react", "react.js", "reactjs"), "React Native": ("react native",), "Next.js": ("next.js", "nextjs"),
    "Vue": ("vue", "vue.js", "vuejs"), "Angular": ("angular",), "Svelte": ("svelte",), "Redux": ("redux",),
    "Node.js": ("node.js", "nodejs", "node js"), "Express.js": ("express.js", "expressjs"), "NestJS": ("nestjs",),
    "Django": ("django",), "FastAPI": ("fastapi",), "Flask": ("flask",), "Spring Boot": ("spring boot", "spring framework", "spring mvc"),
    "Tailwind CSS": ("tailwind", "tailwind css", "tailwindcss"), "HTML": ("html", "html5"), "CSS": ("css", "css3"),
    "GraphQL": ("graphql",), "REST APIs": ("restful", "rest api", "rest apis", "rest-api"), "gRPC": ("grpc",),
    "WebSockets": ("websocket", "websockets"), "Microservices": ("microservices", "microservice"),
    "PostgreSQL": ("postgresql", "postgres"), "MySQL": ("mysql",), "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",), "Neo4j": ("neo4j",), "Elasticsearch": ("elasticsearch", "opensearch"),
    "Kafka": ("kafka",), "RabbitMQ": ("rabbitmq",), "SQLite": ("sqlite",), "DynamoDB": ("dynamodb",),
    "Snowflake": ("snowflake",), "BigQuery": ("bigquery",), "Spark": ("spark", "pyspark"), "Airflow": ("airflow",),
    "dbt": ("dbt",), "ETL": ("etl", "elt"), "Vector Databases": ("vector database", "vector databases", "pinecone", "weaviate", "qdrant", "pgvector", "chroma"),
    "Docker": ("docker", "containers", "containerized"), "Kubernetes": ("kubernetes", "k8s"), "Terraform": ("terraform",),
    "AWS": ("aws", "amazon web services", "ec2", "s3", "lambda"), "GCP": ("gcp", "google cloud"), "Azure": ("azure",),
    "CI/CD": ("ci/cd", "ci cd", "github actions", "jenkins", "gitlab ci"), "Linux": ("linux", "unix"), "Git": ("git",),
    "Celery": ("celery",), "Nginx": ("nginx",),
    "Machine Learning": ("machine learning", "ml", "applied machine learning"), "Deep Learning": ("deep learning",),
    "PyTorch": ("pytorch",), "TensorFlow": ("tensorflow",), "scikit-learn": ("scikit-learn", "sklearn"),
    "LLMs": ("llm", "llms", "large language model", "large language models", "gpt", "openai", "anthropic", "claude"),
    "RAG": ("rag", "retrieval augmented generation", "retrieval-augmented generation"),
    "AI Agents": ("ai agent", "ai agents", "agentic", "multi-agent", "multi-agent systems", "llm agents"),
    "LangChain": ("langchain", "langgraph", "llamaindex"), "Prompt Engineering": ("prompt engineering",),
    "NLP": ("nlp", "natural language processing"), "Computer Vision": ("computer vision",),
    "Hugging Face": ("hugging face", "huggingface", "transformers"), "Ollama": ("ollama",), "Embeddings": ("embeddings", "embedding"),
    "CUDA": ("cuda",), "Pandas": ("pandas",), "NumPy": ("numpy",),
    "Playwright": ("playwright",), "Selenium": ("selenium",), "Web Scraping": ("web scraping", "scraping", "beautifulsoup"),
    "System Design": ("system design",), "Distributed Systems": ("distributed systems", "distributed system"),
    "Data Structures & Algorithms": ("data structures", "algorithms", "dsa"),
    "Automated Testing": ("unit testing", "pytest", "jest", "test automation", "tdd"),
    "Payments": ("payments", "payment", "stripe"), "Figma": ("figma",), "UI/UX": ("ui/ux", "ux", "ui design"),
}

_REQUIRED_HEADINGS = re.compile(
    r"(requirement|qualification|must[- ]have|what you('| wi)ll bring|what you bring|you have|you bring"
    r"|what we('| a)re looking for|about you|who you are|skills|tech stack|stack|experience)", re.I)
_PREFERRED_HEADINGS = re.compile(
    r"(nice[- ]to[- ]have|bonus|preferred|good[- ]to[- ]have|plus|ideally|extra credit|not required)", re.I)
_PREFERRED_INLINE = re.compile(r"(nice to have|a plus|is a plus|bonus|preferred|ideally|good to have)", re.I)
# Role family from the job title. Off-target families cap the fit: a
# Python mention in a hardware or marketing JD is not a shortlist signal.
_TARGET_TITLE = re.compile(
    r"\b(software|engineer|engineering|developer|sde|swe|programmer|full[- ]?stack|front[- ]?end|back[- ]?end"
    r"|platform|devops|sre|ai|ml|machine learning|data|llm|research engineer|member of technical staff|mts"
    r"|forward[- ]deployed|founding engineer|web|mobile|cloud|infrastructure|automation)\b", re.I)
_OFF_TARGET_TITLE = re.compile(
    r"\b(hardware|asic|rtl|fpga|electrical|mechanical|biomechanic\w*|verification (&|and) validation|v&v|analog"
    r"|marketing|sales|account (executive|manager)|business (lead|development)|bd|gtm lead|growth lead|events"
    r"|designer|design lead|ux researcher|user researcher|trader|trading|chief|program manager|project manager"
    r"|product (manager|lead|owner)|talent|recruit\w*|operations|ops lead|legal|finance|accountant|hr"
    r"|customer success|support specialist|copywriter|content)\b", re.I)
_SENIOR_TITLE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|head|architect|manager|director|vp)\b", re.I)
_JUNIOR_TITLE = re.compile(r"\b(intern|internship|junior|jr\.?|new grad|graduate|entry[- ]level|trainee)\b", re.I)


def _alias_regex(alias: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9+#._]){re.escape(alias)}(?![a-z0-9+#_])", re.I)


_ALIAS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (canonical, _alias_regex(alias))
    for canonical, aliases in SKILL_LEXICON.items()
    for alias in sorted(set(aliases) | {canonical.lower()}, key=len, reverse=True)
]


def skills_in(text: str, extra: Iterable[str] = ()) -> set[str]:
    """Canonical skills mentioned in ``text`` (lexicon + extra names)."""
    found: set[str] = set()
    folded = (text or "").replace("’", "'")
    # "React Native" must not also count as "React".
    masked = re.sub(r"react native", "react_native", folded, flags=re.I)
    for canonical, pattern in _ALIAS_PATTERNS:
        source = folded if canonical == "React Native" else masked
        if pattern.search(source):
            found.add(canonical)
    for name in extra:
        name = str(name or "").strip()
        if len(name) >= 2 and _alias_regex(name.lower()).search(masked):
            found.add(canonical_skill(name))
    return found


def canonical_skill(name: str) -> str:
    lowered = str(name or "").strip().lower()
    for canonical, aliases in SKILL_LEXICON.items():
        if lowered == canonical.lower() or lowered in aliases:
            return canonical
    return str(name).strip()


@dataclass
class JobRequirements:
    required: set[str] = field(default_factory=set)
    preferred: set[str] = field(default_factory=set)
    years_required: float | None = None
    title_senior: bool = False
    title_lead: bool = False
    title_junior: bool = False
    title_family: str = "unknown"
    title_skills: set[str] = field(default_factory=set)
    keywords: dict[str, int] = field(default_factory=dict)


_STOP = set(
    "a an and are as at be by for from has have in is it its of on or our that the their this to we will with you your "
    "about across all also any can do etc how into like more new not one out over own team teams us what who work "
    "working years year experience role company help build building strong ability using use well".split()
)


def extract_requirements(jd_text: str, title: str = "", extra_skills: Iterable[str] = ()) -> JobRequirements:
    """Split a JD into required/preferred skills plus years and seniority."""
    req = JobRequirements()
    extra = list(extra_skills)
    section = "neutral"
    saw_required_heading = False
    for raw_line in (jd_text or "").splitlines():
        line = raw_line.strip(" \t-*•#>")
        if not line:
            continue
        heading = len(line) <= 80 and (line.endswith(":") or raw_line.lstrip().startswith("#") or line.isupper()
                                        or len(line.split()) <= 6)
        if heading and _PREFERRED_HEADINGS.search(line):
            section = "preferred"
        elif heading and _REQUIRED_HEADINGS.search(line):
            section, saw_required_heading = "required", True
        found = skills_in(line, extra)
        if not found:
            continue
        if section == "preferred" or _PREFERRED_INLINE.search(line):
            req.preferred |= found
        else:
            req.required |= found
    req.preferred -= req.required
    if not saw_required_heading and not req.required:
        req.required = skills_in(jd_text, extra)
    # A skill in the job title ("Software Engineer - RUST") is the core
    # requirement even when the body never repeats it.
    req.title_skills = skills_in(title or "", extra)
    req.required |= req.title_skills
    req.preferred -= req.title_skills

    years: list[float] = []
    for match in re.finditer(
        r"(\d{1,2})(?:\.\d)?\s*\+?\s*(?:-|–|to)?\s*(?:\d{1,2})?\s*\+?\s*(?:years|yrs)(?:'|’)?\s*(?:of\s+)?([^.\n]{0,60})",
        jd_text or "", re.I,
    ):
        tail = match.group(2).lower()
        if _PREFERRED_INLINE.search(tail):
            continue
        value = float(match.group(1))
        if 0 < value <= 15:
            years.append(value)
    req.years_required = min(years) if years else None
    req.title_senior = bool(_SENIOR_TITLE.search(re.sub(r"member of (the )?technical staff", "mts", title or "", flags=re.I)))
    title_for_level = re.sub(r"member of (the )?technical staff", "mts", title or "", flags=re.I)
    req.title_lead = bool(re.search(r"\b(staff|principal|lead|head|architect|director|vp|chief)\b", title_for_level, re.I))
    if _OFF_TARGET_TITLE.search(title or ""):
        req.title_family = "off_target"
    elif _TARGET_TITLE.search(title or ""):
        req.title_family = "target"
    req.title_junior = bool(_JUNIOR_TITLE.search(title or ""))

    counts: dict[str, int] = {}
    for token in re.findall(r"[a-z][a-z0-9+#.-]{2,}", (jd_text or "").lower()):
        if token not in _STOP:
            counts[token] = counts.get(token, 0) + 1
    req.keywords = counts
    return req


@dataclass
class FitReport:
    score: float
    band: str
    matched_required: list[str]
    missing_required: list[str]
    matched_preferred: list[str]
    missing_preferred: list[str]
    years_required: float | None
    candidate_years: float | None
    reasons: list[str]

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def score_fit(
    requirements: JobRequirements,
    candidate_skills: set[str],
    candidate_years: float | None,
) -> FitReport:
    """0..1 chance-of-shortlist proxy: skill coverage, years, seniority."""
    have = {s.lower() for s in candidate_skills}
    matched_req = sorted(s for s in requirements.required if s.lower() in have)
    missing_req = sorted(s for s in requirements.required if s.lower() not in have)
    matched_pref = sorted(s for s in requirements.preferred if s.lower() in have)
    missing_pref = sorted(s for s in requirements.preferred if s.lower() not in have)
    reasons: list[str] = []

    # Smoothed coverage: with few recognised skills the ratio is noise
    # (1/1 = 100%), so shrink toward neutral 0.5 with a prior of 2 skills.
    prior = 2.0
    req_cov = (len(matched_req) + 0.5 * prior) / (len(requirements.required) + prior)
    if not requirements.required:
        reasons.append("no recognisable required skills in the JD")
    pref_cov = (
        (len(matched_pref) + 0.5 * prior) / (len(requirements.preferred) + prior)
        if requirements.preferred else req_cov
    )
    skill = 0.8 * req_cov + 0.2 * pref_cov

    years_fit = 1.0
    need = requirements.years_required
    if need is not None and candidate_years is not None:
        if candidate_years + 0.5 < need:
            years_fit = max(0.0, 1.0 - (need - candidate_years) / max(need, 1.0))
            reasons.append(f"asks for {need:g}+ years; profile has {candidate_years:g}")
    elif need is not None:
        years_fit = 0.6
        reasons.append("years required but candidate years unknown")

    seniority = 1.0
    if requirements.title_lead and (candidate_years or 0) < 5:
        seniority = 0.45
        reasons.append("lead/staff-level title")
    elif requirements.title_senior and (candidate_years or 0) < 3:
        seniority = 0.6
        reasons.append("senior-level title")
    if requirements.title_junior:
        seniority = min(1.0, seniority + 0.1)

    core = 1.0
    missing_core = sorted(s for s in requirements.title_skills if s.lower() not in have)
    if missing_core:
        core = 0.5
        reasons.append("title skill not on profile: " + ", ".join(missing_core))

    family = 1.0
    if requirements.title_family == "off_target":
        family = 0.3
        reasons.append("role family outside software/AI/data")
    elif requirements.title_family == "unknown":
        family = 0.8
        reasons.append("role family unclear from title")
    score = round(max(0.0, min(1.0, (0.65 * skill + 0.35 * years_fit) * seniority * family * core)), 3)
    band = "strong" if score >= 0.6 else "possible" if score >= 0.4 else "low"
    if missing_req:
        reasons.append("missing required: " + ", ".join(missing_req[:8]))
    return FitReport(score, band, matched_req, missing_req, matched_pref, missing_pref,
                     need, candidate_years, reasons)
