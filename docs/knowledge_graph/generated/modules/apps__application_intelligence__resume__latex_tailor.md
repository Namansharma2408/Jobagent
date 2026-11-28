---
kind: source-module
source_path: apps/application_intelligence/resume/latex_tailor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 59fa7c60bdd97466cfc6f0875bfbf88e52cf5015aa22804cf28e085517fdf12a
---

# apps/application_intelligence/resume/latex_tailor.py

> Fact-preserving per-job resume tailoring from the applicant's own LaTeX. The master is ``data/resume.tex`` (git-ignored, the applicant's real resume). Tailoring only **reorders** what is already there: * bullets inside each Experience / Projects / Achievements entry, most JD-relevant first (pinned bullets such as "Live Links" stay last); * project entries, most relevant first (Experience stays ch…

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/latex_tailor.py` (sha256 `59fa7c60bdd97466…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/latex_tailor.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23399 bytes |
| Source sha256 | `59fa7c60bdd97466cfc6f0875bfbf88e52cf5015aa22804cf28e085517fdf12a` |

## Entry points

- `load_settings` (public_function, line 75)
- `latex_to_text` (public_function, line 97)
- `Section` (public_class, line 116) — via `dataclass`
- `MasterResume` (public_class, line 123) — via `dataclass`
- `parse_master` (public_function, line 135)
- `Relevance` (public_class, line 184) — via `dataclass`
- `tailor_source` (public_function, line 296)
- `verify_permutation` (public_function, line 316)
- `compile_pdf` (public_function, line 360)
- `TailorResult` (public_class, line 410) — via `dataclass`
- `compiled_master` (public_function, line 428)
- `tailor_resume_for_job` (public_function, line 452)
- `candidate_years_from_facts` (public_function, line 546)

## Classes

- `Section` (line 116)
- `MasterResume` (line 123)
  - methods: `text`
- `Relevance` (line 184)
  - methods: `skill_score`, `score`
- `TailorResult` (line 410)
  - methods: `as_dict`

## Functions

- `load_settings(path: Path | None=None)` (line 75)
- `latex_to_text(fragment: str)` (line 97) — Rough plain text of a LaTeX fragment (for scoring, not rendering).
- `_active(line: str)` (line 107)
- `parse_master(path: Path)` (line 135)
- `_split_items(items: str)` (line 162) — Split a comma list, ignoring commas inside braces/parentheses.
- `_stable_sorted(items: list[tuple[int, Any]], key: Callable[[Any], float])` (line 202)
- `_reorder_bullet_runs(lines: list[str], start: int, end: int, rel: Relevance)` (line 210) — Reorder \resumeItem lines inside each item list; returns moves.
- `_reorder_entries(lines: list[str], section: Section, rel: Relevance)` (line 247) — Reorder project entries inside a section; returns (new section lines, moved?).
- `_reorder_skills(lines: list[str], start: int, end: int, rel: Relevance)` (line 269)
- `tailor_source(master: MasterResume, rel: Relevance)` (line 296)
- `verify_permutation(master_text: str, tailored_text: str)` (line 316) — Return problems; empty means the tailored source adds/drops nothing.
- `_package_installed(name: str)` (line 346)
- `compile_pdf(tex_source: str, out_pdf: Path, *, timeout_s: float=60)` (line 360) — Compile with pdflatex in a temp dir. Returns (ok, pages, message).
- `_pdf_text(path: Path)` (line 393)
- `_file_name(master: MasterResume)` (line 423)
- `compiled_master(settings: dict[str, Any] | None=None)` (line 428) — Build (or reuse) the PDF of the current master source.
- `tailor_resume_for_job(*, title: str, company: str, jd_text: str, job_id: str='', candidate_years: float | None=None, settings: dict[str, Any] | None=None)` (line 452) — Return the PDF to upload for this job (tailored, or master on any doubt).
- `_append_index(settings: dict[str, Any], job_id: str, title: str, company: str, result: TailorResult)` (line 530)
- `candidate_years_from_facts(profile: dict[str, Any] | None=None)` (line 546)

## Imports (first-party)

- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__tailor_resume|apps/candidate_intelligence/management/commands/tailor_resume.py]] — evidence: `static_import`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `static_import`

## Related tests

- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `test_reference`

## Configuration referenced

Environment variables:
- `JOBAGENT_AUTOMATION_CONFIG`
- `JOBAGENT_RESUME_TAILORING`

Config/data paths:
- `config/automation.yaml`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

