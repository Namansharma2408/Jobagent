"""Reorder-only resume tailoring (latex_tailor) and JD fit scoring (jd_skills).

Uses a synthetic LaTeX resume; never the applicant's data/resume.tex.
Compilation tests skip when pdflatex is not installed.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from apps.application_intelligence.resume import latex_tailor as lt
from apps.application_intelligence.resume.jd_skills import extract_requirements, score_fit, skills_in

MASTER = r"""\documentclass[11pt]{article}
\usepackage{enumitem}
\newcommand{\resumeItem}[1]{\item\small{#1}}
\newcommand{\resumeItemListStart}{\begin{itemize}}
\newcommand{\resumeItemListEnd}{\end{itemize}}
\begin{document}
\begin{center}{\Huge \scshape Test Person} \end{center}
\section{Technical Skills}
\begin{itemize}[label={}]
  \small{\item{
    \textbf{Languages}{: \textit{C++, Python, JavaScript, SQL}} \\
    \textbf{Infra}{: \textit{Docker, Linux, PostgreSQL}} \\
  }}
\end{itemize}
\section{Experience}
\begin{itemize}
\item Engineer at Example Co
\resumeItemListStart
  \resumeItem{Designed landing pages and improved the onboarding flow.}
  \resumeItem{Built FastAPI and PostgreSQL services for payments.}
  \resumeItem{\textit{Live Links:} example.org}
\resumeItemListEnd
\end{itemize}
\section{Projects}
\begin{itemize}
\item {\textbf{Mobile Game}} \\
\begin{itemize}
  \resumeItem{Made a puzzle game with friends.}
\end{itemize}
\item {\textbf{RAG Assistant}} \\
\begin{itemize}
  \resumeItem{Built a RAG system with Python, LangChain and Neo4j.}
\end{itemize}
% \item {\textbf{Old Project}} \\
% \resumeItem{Commented out and must stay commented.}
\end{itemize}
\section{Leadership}
\resumeItemListStart
  \resumeItem{Club president.}
  \resumeItem{Python study group lead.}
\resumeItemListEnd
\end{document}
"""

JD_AI = """About the role
We build LLM agents for enterprises.

Requirements:
- 1+ years of experience with Python and PostgreSQL
- Experience with RAG and LangChain
- FastAPI services in production

Nice to have:
- Docker and Kubernetes
""" + ("We value ownership and clear communication. " * 10)


@pytest.fixture(autouse=True)
def _no_real_profile_skills(monkeypatch):
    """Never read the applicant's real skills fact in tests."""
    monkeypatch.setattr(lt, "verified_profile_skills", lambda: {})


@pytest.fixture
def master_file(tmp_path: Path) -> Path:
    path = tmp_path / "resume.tex"
    path.write_text(MASTER, encoding="utf-8")
    return path


def _settings(tmp_path: Path, master: Path, **over) -> dict:
    settings = dict(lt._DEFAULTS, master_tex=str(master), output_dir=str(tmp_path / "out"))
    settings.update(over)
    return settings


def _relevance(jd: str = JD_AI, title: str = "AI Engineer") -> lt.Relevance:
    req = extract_requirements(jd, title)
    return lt.Relevance(req.required, req.preferred, req.keywords)


# ---------------------------------------------------------------- JD skills / fit

def test_skill_matching_respects_word_boundaries():
    assert skills_in("Java and Spring Boot") == {"Java", "Spring Boot"}
    assert "Java" not in skills_in("JavaScript only")
    assert skills_in("the rest of the team will go to market and express interest in spring") == set()
    assert skills_in("React Native app") == {"React Native"}
    assert skills_in("golang services") == {"Golang"}


def test_requirements_split_required_and_preferred():
    req = extract_requirements(JD_AI, "AI Engineer")
    assert {"Python", "PostgreSQL", "RAG", "LangChain", "FastAPI"} <= req.required
    assert {"Docker", "Kubernetes"} <= req.preferred
    assert req.years_required == 1


def test_fit_rewards_target_roles_and_caps_off_target_and_senior():
    have = {"Python", "PostgreSQL", "RAG", "LangChain", "FastAPI", "Docker"}
    good = score_fit(extract_requirements(JD_AI, "AI Engineer"), have, 1.0)
    assert good.band == "strong"
    off = score_fit(extract_requirements(JD_AI, "Hardware Engineer"), have, 1.0)
    assert off.band == "low"
    senior_jd = JD_AI.replace("1+ years", "6+ years")
    senior = score_fit(extract_requirements(senior_jd, "Senior Staff Engineer"), have, 1.0)
    assert senior.score < 0.4
    mts = score_fit(extract_requirements(JD_AI, "Member of Technical Staff"), have, 1.0)
    assert mts.band == "strong"


def test_title_skill_is_core_requirement():
    jd = "We build backend services. Requirements: 2+ years building APIs with Python and PostgreSQL."
    have = {"Python", "PostgreSQL"}
    rust = score_fit(extract_requirements(jd, "Software Engineer - RUST"), have, 1.0)
    plain = score_fit(extract_requirements(jd, "Software Engineer"), have, 1.0)
    assert "Rust" in rust.missing_required
    assert rust.score < 0.4 <= plain.score
    assert any("title skill" in r for r in rust.reasons)


def test_fit_smooths_tiny_skill_lists():
    single = score_fit(extract_requirements("Requirements:\nPython\n" + "x " * 200, "Engineer"), {"Python"}, 1.0)
    assert single.score < 1.0


# ---------------------------------------------------------------- reordering

def test_reorders_by_skill_evidence_and_keeps_pinned_last(master_file):
    master = lt.parse_master(master_file)
    text, stats = lt.tailor_source(master, _relevance())
    exp = text[text.index("\\section{Experience}"):text.index("\\section{Projects}")]
    assert exp.index("FastAPI and PostgreSQL") < exp.index("landing pages")
    assert exp.index("landing pages") < exp.index("Live Links")
    proj = text[text.index("\\section{Projects}"):text.index("\\section{Leadership}")]
    assert proj.index("RAG Assistant") < proj.index("Mobile Game")
    assert "Python, C++" in text  # skill item order
    assert stats["project_sections_reordered"] == 1


def test_leadership_and_comments_are_untouched(master_file):
    master = lt.parse_master(master_file)
    text, _ = lt.tailor_source(master, _relevance())
    lead = text[text.index("\\section{Leadership}"):]
    assert lead.index("Club president") < lead.index("Python study group")
    assert "% \\resumeItem{Commented out and must stay commented.}" in text


def test_no_reorder_without_skill_evidence(master_file):
    master = lt.parse_master(master_file)
    jd = "We are a friendly team that values onboarding and landing great flows. " * 10
    text, stats = lt.tailor_source(master, _relevance(jd, "Engineer"))
    assert stats["bullet_lists_reordered"] == 0 and stats["project_sections_reordered"] == 0


def test_tailored_source_is_a_permutation(master_file):
    master = lt.parse_master(master_file)
    text, _ = lt.tailor_source(master, _relevance())
    assert lt.verify_permutation(master.text, text) == []


def test_verification_catches_added_or_changed_content(master_file):
    master = lt.parse_master(master_file)
    text, _ = lt.tailor_source(master, _relevance())
    added = text.replace("\\section{Projects}", "  \\resumeItem{Led a team of 50.}\n\\section{Projects}")
    assert lt.verify_permutation(master.text, added)
    changed = text.replace("Docker, Linux, PostgreSQL", "Docker, Kubernetes, PostgreSQL").replace(
        "PostgreSQL, Docker, Linux", "PostgreSQL, Docker, Kubernetes")
    assert lt.verify_permutation(master.text, changed)


# ---------------------------------------------------------------- end to end

def test_low_fit_short_jd_and_disabled_use_master(tmp_path, master_file, monkeypatch):
    monkeypatch.setattr(lt, "compiled_master", lambda settings=None: (tmp_path / "master.pdf", 1, "stub"))
    st = _settings(tmp_path, master_file)
    low = lt.tailor_resume_for_job(title="Marketing Lead", company="X", jd_text=JD_AI, settings=st)
    assert not low.tailored and low.pdf_path.endswith("master.pdf") and "fit" in low.reason
    short = lt.tailor_resume_for_job(title="AI Engineer", company="X", jd_text="Python", settings=st)
    assert not short.tailored and "too short" in short.reason
    off = lt.tailor_resume_for_job(title="AI Engineer", company="X", jd_text=JD_AI,
                                   settings=_settings(tmp_path, master_file, enabled=False))
    assert not off.tailored and off.reason == "tailoring disabled"
    rows = (tmp_path / "out" / "index.jsonl").read_text().splitlines()
    assert len(rows) == 3 and json.loads(rows[0])["band"] == "low"


def test_unreadable_master_never_raises(tmp_path):
    st = _settings(tmp_path, tmp_path / "missing.tex")
    result = lt.tailor_resume_for_job(title="AI Engineer", company="X", jd_text=JD_AI, settings=st)
    assert result.tailored is False


needs_latex = pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex not installed")


@needs_latex
def test_builds_verifies_and_caches_a_tailored_pdf(tmp_path, master_file):
    st = _settings(tmp_path, master_file)
    first = lt.tailor_resume_for_job(title="AI Engineer", company="Acme", jd_text=JD_AI, job_id="1", settings=st)
    assert first.tailored, first.reason
    assert Path(first.pdf_path).name == "Test_Person_Resume.pdf" and Path(first.pdf_path).is_file()
    assert (Path(first.build_dir) / "report.json").is_file()
    again = lt.tailor_resume_for_job(title="AI Engineer", company="Acme", jd_text=JD_AI, job_id="1", settings=st)
    assert again.reason == "cached tailored resume" and again.pdf_path == first.pdf_path


@needs_latex
def test_missing_unused_package_is_stubbed(tmp_path):
    if lt._package_installed("marvosym"):
        pytest.skip("marvosym installed; stub path not exercised")
    source = MASTER.replace("\\usepackage{enumitem}", "\\usepackage{enumitem}\n\\usepackage{marvosym}")
    ok, pages, message = lt.compile_pdf(source, tmp_path / "x.pdf")
    assert ok, message
    assert pages == 1


# ---------------------------------------------------------------- upload override

def test_resolver_uploads_the_per_job_resume(tmp_path):
    from apps.forms.models import FieldKind, FormField
    from apps.forms.resolver import FormResolver

    pdf = tmp_path / "Tailored.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")

    class _Knowledge:
        def retrieve(self, **kwargs):
            return []

    resolver = FormResolver(profile={}, knowledge=_Knowledge())
    field = FormField(field_id="f", question="Resume", canonical="resume", kind=FieldKind.FILE, required=True)
    resolver.resume_override = str(pdf)
    assert resolver.resolve(field).answer == str(pdf.resolve())
    resolver.resume_override = str(tmp_path / "missing.pdf")
    assert resolver.resolve(field).answer != str(tmp_path / "missing.pdf")


# ---------------------------------------------------------------- verified skill additions

def test_adds_only_jd_requested_verified_skills_to_the_right_row(master_file):
    master = lt.parse_master(master_file)
    req = extract_requirements(JD_AI + "\nRequirements:\nNode.js and Git\n", "AI Engineer")
    profile = {"Node.js": 1.5, "Git": 2, "Haskell": 3, "GraphQL": 0}
    additions = lt.skill_additions(master, req.required | req.preferred, profile)
    assert set(additions) == {"Git"} or set(additions) == {"Git", "Node.js"}
    # Node.js has no Frontend/Backend row in this synthetic resume, Git goes to Infra.
    rel = lt.Relevance(req.required, req.preferred, req.keywords)
    text, stats = lt.tailor_source(master, rel, additions)
    infra = next(line for line in text.splitlines() if "Infra" in line)
    assert "Git" in infra and "Haskell" not in text and "GraphQL" not in text
    assert lt.verify_permutation(master.text, text, stats["skills_added"]) == []


def test_verification_rejects_unverified_additions(master_file):
    master = lt.parse_master(master_file)
    sneaky = master.text.replace("Docker, Linux, PostgreSQL", "Docker, Linux, PostgreSQL, Kubernetes")
    assert lt.verify_permutation(master.text, sneaky, allowed_additions=["Git"])
    assert lt.verify_permutation(master.text, sneaky, allowed_additions=["Kubernetes"]) == []


@needs_latex
def test_tailored_pdf_includes_verified_skill(tmp_path, master_file):
    st = _settings(tmp_path, master_file)
    jd = JD_AI + "\nRequirements:\nGit workflows\n"
    result = lt.tailor_resume_for_job(
        title="AI Engineer", company="Acme", jd_text=jd, settings=st, profile_skills={"Git": 2})
    assert result.tailored, result.reason
    assert result.stats["skills_added"] == ["Git"]
    assert "Git" in (Path(result.build_dir) / "resume.tex").read_text()


def test_old_resume_builds_are_pruned_after_keep_days(tmp_path):
    import os
    import time as _time

    from apps.application_intelligence.resume.latex_tailor import prune_old_builds

    now = _time.time()
    old = tmp_path / "0123456789abcdef"
    fresh = tmp_path / "master-fedcba9876543210"
    other = tmp_path / "not-a-build"
    for folder in (old, fresh, other):
        folder.mkdir()
        (folder / "resume.pdf").write_bytes(b"%PDF")
    (tmp_path / "index.jsonl").write_text("{}\n")
    stale = now - 8 * 86400
    for path in (old, old / "resume.pdf", other, other / "resume.pdf"):
        os.utime(path, (stale, stale))
    assert prune_old_builds({"output_dir": str(tmp_path), "keep_days": 7}, now=now) == 1
    assert not old.exists() and fresh.exists() and other.exists() and (tmp_path / "index.jsonl").exists()
    assert prune_old_builds({"output_dir": str(tmp_path), "keep_days": 0}, now=now + 10**7) == 0
