"""Fact-preserving per-job resume tailoring from the applicant's own LaTeX.

The master is ``data/resume.tex`` (git-ignored, the applicant's real
resume). Tailoring only **reorders** what is already there:

* bullets inside each Experience / Projects / Achievements entry, most
  JD-relevant first (pinned bullets such as "Live Links" stay last);
* project entries, most relevant first (Experience stays chronological);
* the items inside each Technical Skills line, JD skills first.

No sentence is written, rewritten, added or removed, so the tailored
resume cannot claim anything the master does not. This is checked after
every build: the tailored source must be a permutation of the master's
lines, except Skills lines, which must keep the same multiset of items.
Any failure (parse, verification, LaTeX, page overflow) returns the
master PDF instead. A resume problem never blocks an application.

The previous tailoring pipeline (``tailor.py`` + ``intelligence.py``)
appended JD technologies to unrelated bullets ("… mobile app using react,
postgres") and is not used on the application path (see
``docs/knowledge_graph/KNOWN_ISSUES.md`` #K25).

Stdlib only: pdflatex via subprocess; page count from the LaTeX log.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

from .jd_skills import FitReport, canonical_skill, extract_requirements, score_fit, skills_in

logger = logging.getLogger(__name__)

TAILOR_VERSION = "2"

# Which Skills row a canonical skill belongs to (matched against row labels).
_SKILL_ROWS: tuple[tuple[str, frozenset[str]], ...] = (
    (r"language", frozenset({"Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Golang", "Rust", "Ruby",
                             "PHP", "Kotlin", "Swift", "Scala", "SQL", "Bash"})),
    (r"frontend|backend|web|framework", frozenset({
        "React", "React Native", "Next.js", "Vue", "Angular", "Svelte", "Redux", "Node.js", "Express.js", "NestJS",
        "Django", "FastAPI", "Flask", "Spring Boot", "Tailwind CSS", "HTML", "CSS", "GraphQL", "REST APIs", "gRPC",
        "WebSockets", "Microservices", "Celery"})),
    (r"\bai\b|machine learning|\bml\b", frozenset({
        "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "scikit-learn", "LLMs", "RAG", "AI Agents",
        "LangChain", "Prompt Engineering", "NLP", "Computer Vision", "Hugging Face", "Ollama", "Embeddings",
        "Pandas", "NumPy"})),
    (r"database|infra|cloud|devops|tool", frozenset({
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "Neo4j", "Elasticsearch", "Kafka", "RabbitMQ", "SQLite",
        "DynamoDB", "Snowflake", "BigQuery", "Spark", "Airflow", "dbt", "ETL", "Vector Databases", "Docker",
        "Kubernetes", "Terraform", "AWS", "GCP", "Azure", "CI/CD", "Linux", "Git", "Nginx"})),
)


def verified_profile_skills() -> dict[str, float]:
    """Skills the applicant confirmed with years (dashboard fact), years > 0."""
    try:
        from apps.profile.services import get_value

        raw = get_value("default", "skills.experience_years")
    except Exception:
        raw = None
    out: dict[str, float] = {}
    for name, years in (raw or {}).items() if isinstance(raw, dict) else []:
        try:
            value = float(str(years).strip())
        except ValueError:
            continue
        if value > 0 and str(name).strip():
            out[str(name).strip()] = value
    return out


def skill_additions(master: "MasterResume", wanted: set[str], profile_skills: dict[str, float]) -> dict[str, str]:
    """JD skills the applicant verifiably has but the resume omits.

    Returns {display name: row-label regex}. Only lexicon skills with a
    known Skills row qualify, so the item lands in a sensible row."""
    on_resume = {s.lower() for s in master.skills}
    additions: dict[str, str] = {}
    for name in profile_skills:
        canonical = canonical_skill(name)
        if canonical not in wanted or canonical.lower() in on_resume:
            continue
        row = next((pattern for pattern, members in _SKILL_ROWS if canonical in members), None)
        if row:
            additions[name] = row
    return additions

_DEFAULTS: dict[str, Any] = {
    "enabled": True,
    "master_tex": "data/resume.tex",
    "output_dir": "data/tailored_resumes",
    "min_fit": 0.40,
    "use_compiled_master": True,
    "compile_timeout_s": 60,
    "add_verified_skills": True,
    "select_jobs_by_fit": True,
    "keep_days": 7,
}

# Packages that some templates load without using; when missing from the
# TeX installation and none of their commands appear, a stub is written
# into the build directory (never into the applicant's source).
_STUBBABLE_PACKAGES = {
    "marvosym": ("\\Mobilefone", "\\Letter", "\\Email", "\\Telefon", "\\Mundus", "\\Pickup", "\\Lightning",
                 "\\Mobilefone", "\\Faxmachine", "\\Industry", "\\Cross", "\\Checkedbox"),
}

_ITEM_LINE = re.compile(r"^\s*\\resumeItem\{(?P<body>.*)\}\s*$")
_SKILL_LINE = re.compile(r"^(?P<head>\s*\\textbf\{(?P<label>[^}]*)\}\{:\s*\\textit\{)(?P<items>.*)(?P<tail>\}\}\s*\\\\\s*)$")
_ENTRY_START = re.compile(r"^\s*(\\item\s*\{\\textbf\{|\\resumeProjectHeading)")
_SECTION = re.compile(r"^\s*\\section\*?\{(?P<title>[^}]*)\}")
_PINNED = re.compile(r"(live links|links:|portfolio:|github:)", re.I)

_REORDER_BULLET_SECTIONS = re.compile(r"(experience|project|achievement|problem solving|work)", re.I)
_REORDER_ENTRY_SECTIONS = re.compile(r"project", re.I)
_SKILL_SECTIONS = re.compile(r"skill", re.I)


def load_settings(path: Path | None = None) -> dict[str, Any]:
    settings = dict(_DEFAULTS)
    try:
        import yaml

        cfg = path or Path(os.environ.get("JOBAGENT_AUTOMATION_CONFIG", "config/automation.yaml"))
        raw = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        section = raw.get("resume_tailoring") or {}
        if isinstance(section, dict):
            settings.update({k: v for k, v in section.items() if k in _DEFAULTS})
    except Exception:
        pass
    env = os.environ.get("JOBAGENT_RESUME_TAILORING")
    if env is not None:
        settings["enabled"] = env.strip().lower() in {"1", "true", "yes", "on"}
    return settings


# ====================================================================
# Text helpers
# ====================================================================

def latex_to_text(fragment: str) -> str:
    """Rough plain text of a LaTeX fragment (for scoring, not rendering)."""
    text = re.sub(r"\\href\{[^}]*\}\{([^}]*)\}", r"\1", fragment)
    text = re.sub(r"\\(textbf|textit|emph|small|color\{[^}]*\})", " ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", text)
    text = text.replace("\\&", "&").replace("\\%", "%").replace("\\$", "$").replace("\\#", "#")
    text = re.sub(r"[{}~]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _active(line: str) -> bool:
    return not line.lstrip().startswith("%")


# ====================================================================
# Parsed master
# ====================================================================

@dataclass
class Section:
    title: str
    start: int  # index of the \section line
    end: int    # exclusive


@dataclass
class MasterResume:
    path: Path
    lines: list[str]
    sections: list[Section]
    skills: set[str]
    name: str

    @property
    def text(self) -> str:
        return "".join(self.lines)


def parse_master(path: Path) -> MasterResume:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    if not any("\\begin{document}" in line for line in lines):
        raise ValueError("not a LaTeX document")
    starts = [(i, m.group("title")) for i, line in enumerate(lines) if _active(line) and (m := _SECTION.match(line))]
    end_doc = next((i for i, line in enumerate(lines) if line.strip().startswith("\\end{document}")), len(lines))
    sections = [
        Section(title, start, starts[k + 1][0] if k + 1 < len(starts) else end_doc)
        for k, (start, title) in enumerate(starts)
    ]
    skill_names: set[str] = set()
    for line in lines:
        if not _active(line):
            continue
        m = _SKILL_LINE.match(line.rstrip("\n"))
        if m:
            skill_names |= {latex_to_text(i).strip() for i in _split_items(m.group("items"))}
        tech = re.search(r"Tech Stack\}?:\s*(.*?)\}\}", line)
        if tech:
            skill_names |= {s.strip() for s in latex_to_text(tech.group(1)).split(",")}
    skill_names.discard("")
    body = "".join(line for line in lines if _active(line))
    canonical = skills_in(latex_to_text(body), extra=skill_names)
    name_match = re.search(r"\\(?:Huge|huge|LARGE)\s*(?:\\scshape)?\s*([^}\\]+)\}", body)
    return MasterResume(path, lines, sections, canonical, (name_match.group(1).strip() if name_match else ""))


def _split_items(items: str) -> list[str]:
    """Split a comma list, ignoring commas inside braces/parentheses."""
    out, depth, current = [], 0, ""
    for ch in items:
        if ch in "{(":
            depth += 1
        elif ch in "})":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(current)
            current = ""
        else:
            current += ch
    out.append(current)
    return [o for o in (x.strip() for x in out) if o]


# ====================================================================
# Relevance
# ====================================================================

@dataclass
class Relevance:
    required: set[str]
    preferred: set[str]
    keywords: dict[str, int]

    def skill_score(self, latex_fragment: str) -> float:
        found = skills_in(latex_to_text(latex_fragment))
        return 3.0 * len(found & self.required) + 1.5 * len(found & self.preferred)

    def score(self, latex_fragment: str) -> float:
        text = latex_to_text(latex_fragment)
        found = skills_in(text)
        value = 3.0 * len(found & self.required) + 1.5 * len(found & self.preferred)
        tokens = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", text.lower()))
        overlap = sum(min(self.keywords.get(t, 0), 3) for t in tokens)
        return value + 0.25 * min(overlap, 12)


def _stable_sorted(items: list[tuple[int, Any]], key: Callable[[Any], float]) -> list[tuple[int, Any]]:
    return sorted(items, key=lambda pair: (-key(pair[1]), pair[0]))


# ====================================================================
# Reordering
# ====================================================================

def _reorder_bullet_runs(lines: list[str], start: int, end: int, rel: Relevance) -> int:
    """Reorder \\resumeItem lines inside each item list; returns moves."""
    moves = 0
    i = start
    while i < end:
        if not (_active(lines[i]) and _ITEM_LINE.match(lines[i])):
            i += 1
            continue
        slots: list[int] = []
        j = i
        while j < end:
            line = lines[j]
            if _active(line) and _ITEM_LINE.match(line):
                slots.append(j)
            elif line.strip() == "" or re.match(r"^\s*\\vspace\{[^}]*\}\s*$", line):
                pass
            else:
                break
            j += 1
        if len(slots) > 1:
            items = [(k, lines[idx]) for k, idx in enumerate(slots)]
            pinned = [p for p in items if _PINNED.search(p[1])]
            free = [p for p in items if not _PINNED.search(p[1])]
            # Word overlap alone is noise: move bullets only when a JD
            # skill distinguishes them.
            if any(rel.skill_score(text) > 0 for _, text in free):
                ordered = _stable_sorted(free, rel.score) + pinned
            else:
                ordered = items
            if [p[0] for p in ordered] != list(range(len(items))):
                moves += 1
            for idx, (_, text) in zip(slots, ordered):
                lines[idx] = text
        i = j if j > i else i + 1
    return moves


def _reorder_entries(lines: list[str], section: Section, rel: Relevance) -> tuple[list[str], int]:
    """Reorder project entries inside a section; returns (new section lines, moved?)."""
    block = lines[section.start:section.end]
    starts = [k for k, line in enumerate(block) if _active(line) and _ENTRY_START.match(line)]
    if len(starts) < 2:
        return block, 0
    closers = [k for k, line in enumerate(block) if _active(line) and line.strip().startswith("\\end{itemize}")]
    outer_end = max(closers) if closers else len(block)
    if outer_end <= starts[-1]:
        return block, 0
    bounds = list(zip(starts, starts[1:] + [outer_end]))
    entries = [(k, block[a:b]) for k, (a, b) in enumerate(bounds)]
    entry_text = lambda chunk: "".join(l for l in chunk if _active(l))  # noqa: E731
    if not any(rel.skill_score(entry_text(chunk)) > 0 for _, chunk in entries):
        return block, 0
    ordered = _stable_sorted(entries, lambda chunk: rel.score(entry_text(chunk)))
    if [k for k, _ in ordered] == list(range(len(entries))):
        return block, 0
    new_block = block[:starts[0]] + [line for _, chunk in ordered for line in chunk] + block[outer_end:]
    return new_block, 1


def _reorder_skills(
    lines: list[str], start: int, end: int, rel: Relevance, additions: dict[str, str] | None = None,
    added: list[str] | None = None,
) -> int:
    moves = 0
    skill_rows: list[int] = []
    pending = dict(additions or {})
    for idx in range(start, end):
        line = lines[idx]
        if not _active(line):
            continue
        m = _SKILL_LINE.match(line.rstrip("\n"))
        if not m:
            continue
        skill_rows.append(idx)
        items = _split_items(m.group("items"))
        label = latex_to_text(m.group("label")).lower()
        for name, pattern in list(pending.items()):
            if re.search(pattern, label):
                items.append(name.replace("&", "\\&"))
                pending.pop(name)
                if added is not None:
                    added.append(name)
        ordered = [it for _, it in _stable_sorted(list(enumerate(items)), rel.skill_score)]
        original = _split_items(m.group("items"))
        if ordered != original:
            moves += 1
            newline = "\n" if line.endswith("\n") else ""
            lines[idx] = m.group("head") + ", ".join(ordered) + m.group("tail") + newline
    if len(skill_rows) > 1:
        rows = [(k, lines[idx]) for k, idx in enumerate(skill_rows)]
        ordered_rows = _stable_sorted(rows, rel.skill_score)
        if [k for k, _ in ordered_rows] != list(range(len(rows))):
            moves += 1
            for idx, (_, text) in zip(skill_rows, ordered_rows):
                lines[idx] = text
    return moves


def tailor_source(
    master: MasterResume, rel: Relevance, additions: dict[str, str] | None = None,
) -> tuple[str, dict[str, Any]]:
    lines = list(master.lines)
    added: list[str] = []
    stats: dict[str, Any] = {
        "bullet_lists_reordered": 0, "project_sections_reordered": 0, "skill_rows_reordered": 0,
        "skills_added": added,
    }
    # Process sections from the bottom so earlier indices stay valid.
    for section in sorted(master.sections, key=lambda s: s.start, reverse=True):
        if _REORDER_ENTRY_SECTIONS.search(section.title):
            new_block, moved = _reorder_entries(lines, section, rel)
            lines[section.start:section.end] = new_block
            stats["project_sections_reordered"] += moved
        if _REORDER_BULLET_SECTIONS.search(section.title):
            stats["bullet_lists_reordered"] += _reorder_bullet_runs(lines, section.start, section.end, rel)
        if _SKILL_SECTIONS.search(section.title):
            stats["skill_rows_reordered"] += _reorder_skills(
                lines, section.start, section.end, rel, additions, added)
    return "".join(lines), stats


# ====================================================================
# Verification
# ====================================================================

def verify_permutation(master_text: str, tailored_text: str, allowed_additions: Iterable[str] = ()) -> list[str]:
    """Return problems; empty means nothing was dropped and the only new
    content is skill items from ``allowed_additions`` (verified facts)."""
    problems: list[str] = []

    def split(text: str) -> tuple[list[str], list[list[str]]]:
        plain, skills = [], []
        for line in text.splitlines():
            m = _SKILL_LINE.match(line) if _active(line) else None
            if m:
                skills.append(sorted(i.strip() for i in _split_items(m.group("items"))))
            else:
                plain.append(line.rstrip())
        return plain, skills

    master_plain, master_skills = split(master_text)
    tailored_plain, tailored_skills = split(tailored_text)
    if sorted(master_plain) != sorted(tailored_plain):
        problems.append("tailored source is not a permutation of the master lines")
    allowed = {a.replace("&", "\\&") for a in allowed_additions} | set(allowed_additions)
    master_items = sorted(i for row in master_skills for i in row)
    tailored_items = sorted(i for row in tailored_skills for i in row)
    remaining = list(tailored_items)
    for item in master_items:
        if item in remaining:
            remaining.remove(item)
        else:
            problems.append(f"skill item dropped: {item}")
    extra = [i for i in remaining if i not in allowed]
    if extra:
        problems.append("unverified skill items added: " + ", ".join(extra))
    if len(master_skills) != len(tailored_skills):
        problems.append("skill rows added or removed")
    return problems


# ====================================================================
# Compilation
# ====================================================================

_KPSE_CACHE: dict[str, bool] = {}


def _package_installed(name: str) -> bool:
    if name not in _KPSE_CACHE:
        kpse = shutil.which("kpsewhich")
        if kpse is None:
            _KPSE_CACHE[name] = True  # cannot tell; let LaTeX decide
        else:
            try:
                out = subprocess.run([kpse, f"{name}.sty"], capture_output=True, text=True, timeout=10)
                _KPSE_CACHE[name] = bool(out.stdout.strip())
            except Exception:
                _KPSE_CACHE[name] = True
    return _KPSE_CACHE[name]


def compile_pdf(tex_source: str, out_pdf: Path, *, timeout_s: float = 60) -> tuple[bool, int | None, str]:
    """Compile with pdflatex in a temp dir. Returns (ok, pages, message)."""
    engine = shutil.which("pdflatex")
    if engine is None:
        return False, None, "pdflatex not installed"
    with tempfile.TemporaryDirectory(prefix="jobagent-resume-") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "resume.tex").write_text(tex_source, encoding="utf-8")
        for package, commands in _STUBBABLE_PACKAGES.items():
            uses_package = re.search(rf"\\usepackage(\[[^\]]*\])?\{{{package}\}}", tex_source)
            if uses_package and not _package_installed(package) and not any(c in tex_source for c in commands):
                (tmp_path / f"{package}.sty").write_text(
                    f"\\ProvidesPackage{{{package}}}[jobagent stub: package not installed and unused]\n",
                    encoding="utf-8",
                )
        try:
            run = subprocess.run(
                [engine, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "resume.tex"],
                cwd=tmp_path, capture_output=True, text=True, timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return False, None, "pdflatex timed out"
        log = (tmp_path / "resume.log").read_text(encoding="utf-8", errors="replace") if (tmp_path / "resume.log").exists() else run.stdout
        pdf = tmp_path / "resume.pdf"
        if run.returncode != 0 or not pdf.exists():
            error = next((l for l in log.splitlines() if l.startswith("!")), "pdflatex failed")
            return False, None, error[:200]
        pages_match = re.search(r"Output written on resume\.pdf \((\d+) pages?", log)
        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pdf, out_pdf)
        return True, int(pages_match.group(1)) if pages_match else None, "ok"


def _pdf_text(path: Path) -> str | None:
    try:
        import pdfplumber  # optional, not a declared dependency
    except Exception:
        return None
    try:
        with pdfplumber.open(str(path)) as pdf:
            return " ".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        return None


# ====================================================================
# Public API
# ====================================================================

@dataclass
class TailorResult:
    pdf_path: str | None
    tailored: bool
    reason: str
    fit: dict[str, Any] | None = None
    stats: dict[str, int] = field(default_factory=dict)
    build_dir: str | None = None
    seconds: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def _file_name(master: MasterResume) -> str:
    name = re.sub(r"[^A-Za-z0-9]+", "_", master.name).strip("_")
    return f"{name}_Resume.pdf" if name else "Resume.pdf"


def compiled_master(settings: dict[str, Any] | None = None) -> tuple[Path | None, int | None, str]:
    """Build (or reuse) the PDF of the current master source."""
    settings = settings or load_settings()
    master_path = Path(settings["master_tex"])
    try:
        master = parse_master(master_path)
    except Exception as exc:
        return None, None, f"master unreadable: {type(exc).__name__}"
    digest = hashlib.sha256((TAILOR_VERSION + master.text).encode("utf-8")).hexdigest()[:16]
    out_dir = Path(settings["output_dir"]) / f"master-{digest}"
    out_pdf = out_dir / _file_name(master)
    meta = out_dir / "build.json"
    if out_pdf.exists() and meta.exists():
        try:
            return out_pdf, json.loads(meta.read_text()).get("pages"), "cached"
        except Exception:
            pass
    ok, pages, message = compile_pdf(master.text, out_pdf, timeout_s=float(settings["compile_timeout_s"]))
    if not ok:
        return None, None, message
    meta.write_text(json.dumps({"pages": pages, "source": str(master_path)}))
    return out_pdf, pages, "built"


_BUILD_DIR = re.compile(r"^(master-)?[0-9a-f]{16}$")
_PRUNED: set[str] = set()


def prune_old_builds(settings: dict[str, Any], *, now: float | None = None) -> int:
    """Delete per-job build folders older than ``keep_days`` (default 7).

    Only ``<sha16>`` / ``master-<sha16>`` folders directly under
    ``output_dir`` are touched; ``index.jsonl`` (the audit log) is kept.
    Returns the number of folders removed.
    """
    import shutil

    keep_days = settings.get("keep_days", 7)
    if keep_days is None or float(keep_days) <= 0:
        return 0
    root = Path(settings["output_dir"])
    cutoff = (now if now is not None else time.time()) - float(keep_days) * 86400
    removed = 0
    try:
        entries = list(root.iterdir())
    except OSError:
        return 0
    for entry in entries:
        if not entry.is_dir() or not _BUILD_DIR.match(entry.name):
            continue
        try:
            newest = max([entry.stat().st_mtime] + [f.stat().st_mtime for f in entry.iterdir()])
        except OSError:
            continue
        if newest < cutoff:
            shutil.rmtree(entry, ignore_errors=True)
            removed += 1
    return removed


def tailor_resume_for_job(
    *,
    title: str,
    company: str,
    jd_text: str,
    job_id: str = "",
    candidate_years: float | None = None,
    settings: dict[str, Any] | None = None,
    profile_skills: dict[str, float] | None = None,
) -> TailorResult:
    """Return the PDF to upload for this job (tailored, or master on any doubt)."""
    started = time.monotonic()
    settings = settings or load_settings()
    root_key = str(settings.get("output_dir"))
    if root_key not in _PRUNED:  # once per process and output folder
        _PRUNED.add(root_key)
        try:
            removed = prune_old_builds(settings)
            if removed:
                print(f"[resume] removed {removed} resume build(s) older than {settings.get('keep_days')} days")
        except Exception:
            pass

    def finish(result: TailorResult) -> TailorResult:
        result.seconds = round(time.monotonic() - started, 2)
        _append_index(settings, job_id, title, company, result)
        return result

    master_pdf, master_pages, master_msg = compiled_master(settings)
    fallback = str(master_pdf) if master_pdf and settings.get("use_compiled_master") else None

    try:
        master = parse_master(Path(settings["master_tex"]))
    except Exception as exc:
        return finish(TailorResult(fallback, False, f"master unreadable ({type(exc).__name__})"))

    requirements = extract_requirements(jd_text or "", title, extra_skills=master.skills)
    if profile_skills is None:
        profile_skills = verified_profile_skills() if settings.get("add_verified_skills", True) else {}
    additions = skill_additions(master, requirements.required | requirements.preferred, profile_skills)
    shown_skills = set(master.skills) | {canonical_skill(name) for name in additions}
    fit: FitReport = score_fit(requirements, shown_skills, candidate_years)
    fit_dict = fit.as_dict()

    if not settings.get("enabled"):
        return finish(TailorResult(fallback, False, "tailoring disabled", fit_dict))
    if len((jd_text or "").strip()) < 200:
        return finish(TailorResult(fallback, False, "job description missing or too short", fit_dict))
    if fit.score < float(settings["min_fit"]):
        return finish(TailorResult(fallback, False, f"fit {fit.score:.2f} below {settings['min_fit']}", fit_dict))
    if master_pdf is None:
        return finish(TailorResult(None, False, f"master does not compile ({master_msg})", fit_dict))

    relevance = Relevance(requirements.required, requirements.preferred, requirements.keywords)
    tailored_text, stats = tailor_source(master, relevance, additions)
    problems = verify_permutation(master.text, tailored_text, stats["skills_added"])
    if problems:
        return finish(TailorResult(fallback, False, "verification failed: " + "; ".join(problems), fit_dict, stats))
    if tailored_text == master.text:
        return finish(TailorResult(fallback, False, "master order already optimal", fit_dict, stats))

    digest = hashlib.sha256(
        "\x00".join([TAILOR_VERSION, master.text, title or "", company or "", jd_text,
                     json.dumps(sorted(additions))]).encode("utf-8")
    ).hexdigest()[:16]
    out_dir = Path(settings["output_dir"]) / digest
    out_pdf = out_dir / _file_name(master)
    report_path = out_dir / "report.json"
    if out_pdf.exists() and report_path.exists():
        return finish(TailorResult(str(out_pdf), True, "cached tailored resume", fit_dict, stats, str(out_dir)))

    timeout = float(settings["compile_timeout_s"])
    ok, pages, message = compile_pdf(tailored_text, out_pdf, timeout_s=timeout)
    if ok and master_pages and pages and pages > master_pages and stats["skills_added"]:
        # Added skills pushed it over the page budget. Drop the least
        # relevant additions one at a time (required before preferred)
        # and keep the largest set that still fits.
        ranked = sorted(
            additions,
            key=lambda name: (canonical_skill(name) not in requirements.required, name),
        )
        dropped: list[str] = []
        while ranked and ok and pages and pages > master_pages:
            dropped.append(ranked.pop())
            subset = {name: additions[name] for name in ranked}
            tailored_text, stats = tailor_source(master, relevance, subset)
            ok, pages, message = compile_pdf(tailored_text, out_pdf, timeout_s=timeout)
        stats["skills_dropped_for_length"] = dropped
    if not ok:
        return finish(TailorResult(fallback, False, f"LaTeX failed ({message})", fit_dict, stats))
    if master_pages and pages and pages > master_pages:
        out_pdf.unlink(missing_ok=True)
        return finish(TailorResult(fallback, False, f"tailored resume grew to {pages} pages", fit_dict, stats))

    pdf_text = _pdf_text(out_pdf)
    if pdf_text is not None and master.name:
        folded = re.sub(r"\s+", " ", pdf_text).lower()
        if master.name.lower() not in folded:
            out_pdf.unlink(missing_ok=True)
            return finish(TailorResult(fallback, False, "name missing from PDF text", fit_dict, stats))

    (out_dir / "resume.tex").write_text(tailored_text, encoding="utf-8")
    report_path.write_text(json.dumps({
        "job_id": job_id, "title": title, "company": company, "fit": fit_dict,
        "stats": stats, "pages": pages, "version": TAILOR_VERSION,
    }, indent=2), encoding="utf-8")
    return finish(TailorResult(str(out_pdf), True, "tailored", fit_dict, stats, str(out_dir)))


def _append_index(settings: dict[str, Any], job_id: str, title: str, company: str, result: TailorResult) -> None:
    try:
        root = Path(settings["output_dir"])
        root.mkdir(parents=True, exist_ok=True)
        fit = result.fit or {}
        row = {
            "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "job_id": job_id, "title": title, "company": company,
            "tailored": result.tailored, "reason": result.reason, "fit": fit.get("score"), "band": fit.get("band"),
            "missing_required": fit.get("missing_required", []), "pdf": result.pdf_path, "seconds": result.seconds,
        }
        with (root / "index.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
    except Exception:
        pass


def candidate_years_from_facts(profile: dict[str, Any] | None = None) -> float | None:
    try:
        from apps.profile.services import get_value

        # Fit compares with the years a JD asks for, which count all
        # development experience (student/freelance work included), not
        # only paid employment.
        for key in ("experience.developer_years", "experience.total_years"):
            value = get_value("default", key)
            if value is not None:
                return float(value)
    except Exception:
        pass
    try:
        return float((profile or {}).get("experience_years"))
    except (TypeError, ValueError):
        return None
