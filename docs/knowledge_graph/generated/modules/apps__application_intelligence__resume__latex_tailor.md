---
kind: source-module
source_path: apps/application_intelligence/resume/latex_tailor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: d4267d5f338a9f2b5e99be78357c4a5f39f4371c9b365904ba6c5b6bd09e974a
---

# apps/application_intelligence/resume/latex_tailor.py

> Fact-preserving per-job resume tailoring from the applicant's own LaTeX. The master is ``data/resume.tex`` (git-ignored, the applicant's real resume). Tailoring only **reorders** what is already there: * bullets inside each Experience / Projects / Achievements entry, most JD-relevant first (pinned bullets such as "Live Links" stay last); * project entries, most relevant first (Experience stays ch…

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/latex_tailor.py` (sha256 `d4267d5f338a9f2b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/latex_tailor.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 30679 bytes |
| Source sha256 | `d4267d5f338a9f2b5e99be78357c4a5f39f4371c9b365904ba6c5b6bd09e974a` |

## Entry points

- `verified_profile_skills` (public_function, line 66)
- `skill_additions` (public_function, line 85)
- `load_settings` (public_function, line 132)
- `latex_to_text` (public_function, line 154)
- `Section` (public_class, line 173) — via `dataclass`
- `MasterResume` (public_class, line 180) — via `dataclass`
- `parse_master` (public_function, line 192)
- `Relevance` (public_class, line 241) — via `dataclass`
- `tailor_source` (public_function, line 365)
- `verify_permutation` (public_function, line 392)
- `compile_pdf` (public_function, line 449)
- `TailorResult` (public_class, line 499) — via `dataclass`
- `compiled_master` (public_function, line 517)
- `prune_old_builds` (public_function, line 545)
- `tailor_resume_for_job` (public_function, line 577)
- `candidate_years_from_facts` (public_function, line 702)

## Classes

- `Section` (line 173)
- `MasterResume` (line 180)
  - methods: `text`
- `Relevance` (line 241)
  - methods: `skill_score`, `score`
- `TailorResult` (line 499)
  - methods: `as_dict`

## Functions

- `verified_profile_skills()` (line 66) — Skills the applicant confirmed with years (dashboard fact), years > 0.
- `skill_additions(master: 'MasterResume', wanted: set[str], profile_skills: dict[str, float])` (line 85) — JD skills the applicant verifiably has but the resume omits. Returns {display name: row-label regex}. Only lexicon skills with a known Skills row qualify, so the item lands in a sensible row.
- `load_settings(path: Path | None=None)` (line 132)
- `latex_to_text(fragment: str)` (line 154) — Rough plain text of a LaTeX fragment (for scoring, not rendering).
- `_active(line: str)` (line 164)
- `parse_master(path: Path)` (line 192)
- `_split_items(items: str)` (line 219) — Split a comma list, ignoring commas inside braces/parentheses.
- `_stable_sorted(items: list[tuple[int, Any]], key: Callable[[Any], float])` (line 259)
- `_reorder_bullet_runs(lines: list[str], start: int, end: int, rel: Relevance)` (line 267) — Reorder \resumeItem lines inside each item list; returns moves.
- `_reorder_entries(lines: list[str], section: Section, rel: Relevance)` (line 304) — Reorder project entries inside a section; returns (new section lines, moved?).
- `_reorder_skills(lines: list[str], start: int, end: int, rel: Relevance, additions: dict[str, str] | None=None, added: list[str] | None=None)` (line 326)
- `tailor_source(master: MasterResume, rel: Relevance, additions: dict[str, str] | None=None)` (line 365)
- `verify_permutation(master_text: str, tailored_text: str, allowed_additions: Iterable[str]=())` (line 392) — Return problems; empty means nothing was dropped and the only new content is skill items from ``allowed_additions`` (verified facts).
- `_package_installed(name: str)` (line 435)
- `compile_pdf(tex_source: str, out_pdf: Path, *, timeout_s: float=60)` (line 449) — Compile with pdflatex in a temp dir. Returns (ok, pages, message).
- `_pdf_text(path: Path)` (line 482)
- `_file_name(master: MasterResume)` (line 512)
- `compiled_master(settings: dict[str, Any] | None=None)` (line 517) — Build (or reuse) the PDF of the current master source.
- `prune_old_builds(settings: dict[str, Any], *, now: float | None=None)` (line 545) — Delete per-job build folders older than ``keep_days`` (default 7). Only ``<sha16>`` / ``master-<sha16>`` folders directly under ``output_dir`` are touched; ``index.jsonl`` (the audit log) is kept. Re…
- `tailor_resume_for_job(*, title: str, company: str, jd_text: str, job_id: str='', candidate_years: float | None=None, settings: dict[str, Any] | None=None, profile_skills: dict[str, float] | None=None)` (line 577) — Return the PDF to upload for this job (tailored, or master on any doubt).
- `_append_index(settings: dict[str, Any], job_id: str, title: str, company: str, result: TailorResult)` (line 686)
- `candidate_years_from_facts(profile: dict[str, Any] | None=None)` (line 702)

## Imports (first-party)

- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__tailor_resume|apps/candidate_intelligence/management/commands/tailor_resume.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `static_import`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `test_reference`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `test_reference`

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

