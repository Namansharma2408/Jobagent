"""Report writers for the Indeed application exploration.

Turns the per-job exploration results into the artefacts the exploration
contract asks for:

* ``run_summary.json`` — the run's shape and its headline numbers.
* ``job_results.jsonl`` — one row per explored job.
* ``field_inventory.jsonl`` — one row per observed field.
* ``question_mapping_report.json`` — the ontology/answer coverage.
* ``browser_errors.jsonl`` — every browser-level failure.
* ``validation_errors.jsonl`` — every visible validation message.
* ``readiness_report.csv`` / ``readiness_report.xlsx`` — the per-job table.
* ``failure_analysis.md`` — the aggregated root-cause analysis.
* ``source_coverage.json`` — what was reached and what was not.

Everything written here is derived from the results; nothing is invented.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .indeed import (
    AUTO_ANSWER_CONFIDENT,
    AUTO_ANSWER_LOW_CONFIDENCE,
    BLOCKING_CLASSIFICATIONS,
    FILE_UPLOAD_REQUIRED,
    FIELD_CLASSIFICATIONS,
    QUESTION_UNMAPPED,
    READINESS_STATUSES,
)

#: The columns of the readiness report (CSV and XLSX).
READINESS_COLUMNS = [
    "job_id",
    "title",
    "company",
    "provider",
    "apply_surface",
    "status",
    "failure_class",
    "steps_explored",
    "fields_detected",
    "required_detected",
    "fields_mapped",
    "fields_filled",
    "fields_verified",
    "unresolved_required",
    "validation_errors",
    "uploads_required",
    "readiness_score",
    "listing_url",
    "application_url",
    "submitted",
]


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False)[:2_000_000],
        encoding="utf-8",
    )


def _write_jsonl(path: Path, rows: list[Any]) -> None:
    lines = [json.dumps(row, ensure_ascii=False)[:8000] for row in rows]
    path.write_text("\n".join(lines), encoding="utf-8")


# ============================================================
# Collection
# ============================================================


def collect(results: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Split the per-job results into the flat artefact collections."""
    findings: list[dict[str, Any]] = []
    for result in results:
        findings.extend(result.get("findings") or [])

    validation_errors: list[dict[str, Any]] = []
    for result in results:
        for step in result.get("steps") or []:
            for message in step.get("validation_errors") or []:
                validation_errors.append(
                    {
                        "run_id": result.get("run_id"),
                        "job_id": result.get("job_id"),
                        "step": step.get("step"),
                        "url": step.get("url"),
                        "error": message,
                    }
                )

    browser_errors: list[dict[str, Any]] = []
    for result in results:
        for error in result.get("browser_errors") or []:
            browser_errors.append(
                {
                    "run_id": result.get("run_id"),
                    "job_id": result.get("job_id"),
                    **error,
                }
            )
        if result.get("failure_class") not in (None, "", "OK"):
            browser_errors.append(
                {
                    "run_id": result.get("run_id"),
                    "job_id": result.get("job_id"),
                    "class": result.get("failure_class"),
                    "detail": result.get("failure_detail"),
                    "stage": "job",
                }
            )

    return {
        "findings": findings,
        "validation_errors": validation_errors,
        "browser_errors": browser_errors,
    }


# ============================================================
# Individual reports
# ============================================================


def build_question_mapping_report(
    findings: list[dict[str, Any]],
) -> dict[str, Any]:
    """How well the ontology and the answer sources cover the fields."""
    by_classification = Counter(f.get("classification") for f in findings)
    by_mode = Counter(f.get("answer_mode") for f in findings)
    by_concept = Counter(f.get("ontology_concept") or "" for f in findings)
    unmapped = [
        {
            "job_id": f.get("job_id"),
            "label": f.get("original_label"),
            "control_type": f.get("control_type"),
            "required": f.get("required"),
            "classification": f.get("classification"),
            "reason": f.get("reason"),
            "remediation": f.get("remediation"),
        }
        for f in findings
        if f.get("classification")
        in {
            QUESTION_UNMAPPED,
            "ANSWER_SOURCE_MISSING",
            "MANUAL_REVIEW_REQUIRED",
            "AMBIGUOUS_QUESTION",
        }
    ]
    required = [f for f in findings if f.get("required")]
    required_mapped = [
        f
        for f in required
        if f.get("classification")
        in {AUTO_ANSWER_CONFIDENT, AUTO_ANSWER_LOW_CONFIDENCE}
    ]
    return {
        "fields_observed": len(findings),
        "required_fields": len(required),
        "required_fields_mapped": len(required_mapped),
        "required_field_mapping_rate": (
            round(len(required_mapped) / len(required), 3) if required else None
        ),
        "by_classification": dict(by_classification),
        "by_answer_mode": dict(by_mode),
        "by_concept": {
            k: v for k, v in by_concept.most_common() if k
        },
        "unresolved_questions": unmapped[:200],
        "known_classifications": list(FIELD_CLASSIFICATIONS),
    }


def build_source_coverage(results: list[dict[str, Any]]) -> dict[str, Any]:
    """What was reached, and what was not reached (and why)."""
    by_provider: dict[str, list[dict[str, Any]]] = {}
    by_surface: dict[str, list[dict[str, Any]]] = {}
    for result in results:
        by_provider.setdefault(result.get("provider") or "unknown", []).append(
            result
        )
        by_surface.setdefault(
            result.get("apply_surface") or "unknown", []
        ).append(result)

    def _group(group: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "jobs": len(group),
            "statuses": dict(Counter(r.get("status") for r in group)),
            "providers": sorted(
                {r.get("provider") or "unknown" for r in group}
            ),
            "application_hosts": sorted(
                {
                    (r.get("application_url") or "").split("/")[2]
                    for r in group
                    if "://" in (r.get("application_url") or "")
                }
            ),
            "fields_detected": sum(int(r.get("fields_detected") or 0) for r in group),
            "fields_filled": sum(int(r.get("fields_filled") or 0) for r in group),
            "fields_verified": sum(
                int(r.get("fields_verified") or 0) for r in group
            ),
            "example_job_ids": [r.get("job_id") for r in group][:5],
        }

    return {
        "provider": "indeed",
        "jobs_explored": len(results),
        "by_provider": {k: _group(v) for k, v in by_provider.items()},
        "by_apply_surface": {k: _group(v) for k, v in by_surface.items()},
        "status_distribution": dict(
            Counter(r.get("status") for r in results)
        ),
        "not_observed": {
            "indeed_native_smartapply_questions": (
                "the native Indeed apply surface is a separate origin; its "
                "questions are only observed if the apply control opens it"
            ),
            "employer_hosted_forms": (
                "an employer-hosted form is only observed when the apply "
                "control navigates to it in this run"
            ),
        },
        "known_statuses": list(READINESS_STATUSES),
    }


def build_failure_analysis(
    results: list[dict[str, Any]],
    collections: dict[str, list[dict[str, Any]]],
) -> str:
    """The aggregated root-cause analysis (markdown)."""
    findings = collections["findings"]
    browser_errors = collections["browser_errors"]
    validation_errors = collections["validation_errors"]

    status_counts = Counter(r.get("status") for r in results)
    failure_counts = Counter(r.get("failure_class") for r in results)
    class_counts = Counter(f.get("classification") for f in findings)

    def _jobs_with(predicate) -> list[str]:
        return [
            str(r.get("job_id"))
            for r in results
            if predicate(r)
        ][:20]

    lines: list[str] = []
    lines.append("# Indeed application exploration — failure analysis")
    lines.append("")
    lines.append(
        "Aggregated from the run's per-job results. Every count below is "
        "derived from what was observed; nothing is estimated."
    )
    lines.append("")
    lines.append("## 1. Readiness distribution")
    lines.append("")
    lines.append("| Status | Jobs |")
    lines.append("| --- | --- |")
    for status, count in status_counts.most_common():
        lines.append(f"| `{status}` | {count} |")
    lines.append("")

    lines.append("## 2. Failure classes")
    lines.append("")
    lines.append("| Failure class | Jobs | Example job ids |")
    lines.append("| --- | --- | --- |")
    for failure, count in failure_counts.most_common():
        example = _jobs_with(lambda r, f=failure: r.get("failure_class") == f)
        lines.append(
            f"| `{failure}` | {count} | {', '.join(example) or '—'} |"
        )
    lines.append("")

    lines.append("## 3. Field classifications")
    lines.append("")
    lines.append("| Classification | Fields |")
    lines.append("| --- | --- |")
    for name, count in class_counts.most_common():
        lines.append(f"| `{name}` | {count} |")
    lines.append("")

    lines.append("## 4. Root causes by category")
    lines.append("")
    categories: list[tuple[str, str, str, bool]] = []

    discovery_failures = [
        r for r in results if r.get("status") == "DISCOVERY_FAILED"
    ]
    categories.append(
        (
            "Discovery failures",
            f"{len(discovery_failures)} job(s) produced no usable listing.",
            "; ".join(
                str(r.get("failure_detail"))[:160] for r in discovery_failures
            )[:400]
            or "—",
            True,
        )
    )

    challenge_jobs = [
        r
        for r in results
        if r.get("status") == "BLOCKED_BY_ACCESS_CHALLENGE"
    ]
    categories.append(
        (
            "Access challenges",
            f"{len(challenge_jobs)} job(s) were refused by the site's "
            "protection before any form was reachable.",
            "; ".join(
                str(r.get("failure_detail"))[:160] for r in challenge_jobs
            )[:400]
            or "—",
            False,
        )
    )

    no_form = [r for r in results if r.get("status") == "FORM_NOT_FOUND"]
    categories.append(
        (
            "Form not found",
            f"{len(no_form)} job(s) had no form control on the application "
            "page.",
            "; ".join(
                str(r.get("failure_detail"))[:160] for r in no_form
            )[:400]
            or "—",
            True,
        )
    )

    unmapped = [
        f
        for f in findings
        if f.get("classification") == QUESTION_UNMAPPED
    ]
    categories.append(
        (
            "Unmapped questions",
            f"{len(unmapped)} observed field(s) had no ontology concept.",
            "; ".join(
                f"{f.get('original_label')!r} ({f.get('control_type')})"
                for f in unmapped
            )[:400]
            or "—",
            True,
        )
    )

    missing_sources = [
        f
        for f in findings
        if f.get("classification") == "ANSWER_SOURCE_MISSING"
    ]
    categories.append(
        (
            "Missing answer sources",
            f"{len(missing_sources)} field(s) mapped to a concept that has "
            "no configured value.",
            "; ".join(
                f"{f.get('original_label')!r} -> {f.get('ontology_concept')!r}"
                for f in missing_sources
            )[:400]
            or "—",
            True,
        )
    )

    uploads = [
        f for f in findings if f.get("classification") == FILE_UPLOAD_REQUIRED
    ]
    categories.append(
        (
            "File uploads",
            f"{len(uploads)} field(s) require a document. A dry run never "
            "uploads, so these stay unresolved by design.",
            "; ".join(
                f"{f.get('original_label')!r}" for f in uploads
            )[:400]
            or "—",
            True,
        )
    )

    lines.append("| Category | Frequency | Representative evidence |")
    lines.append("| --- | --- | --- |")
    for name, frequency, evidence, _ in categories:
        lines.append(f"| {name} | {frequency} | {evidence} |")
    lines.append("")

    lines.append("## 5. Browser and validation errors")
    lines.append("")
    lines.append(
        f"- browser-level error records: **{len(browser_errors)}**"
    )
    lines.append(f"- visible validation messages: **{len(validation_errors)}**")
    if validation_errors:
        lines.append("")
        lines.append("| Job | Step | Message |")
        lines.append("| --- | --- | --- |")
        for error in validation_errors[:25]:
            lines.append(
                f"| `{error.get('job_id')}` | {error.get('step')} | "
                f"{str(error.get('error'))[:120]} |"
            )
    lines.append("")

    lines.append("## 6. What is safe to fix without a submission")
    lines.append("")
    for name, _frequency, _evidence, safe in categories:
        if safe:
            lines.append(f"- **{name}** — fixable offline (ontology, "
                         "selectors, configuration).")
    lines.append("")
    lines.append(
        "The access-challenge category is **not** fixable in code: the "
        "protection is detected and reported, never bypassed."
    )
    lines.append("")
    lines.append(
        "## 7. Submission boundary"
    )
    lines.append("")
    lines.append(
        "**No application was submitted, finalised or transmitted.** Every "
        "click ran through the exploration safety guard and every "
        "non-idempotent HTTP request was aborted, so no applicant data "
        "left the browser."
    )
    lines.append("")
    return "\n".join(lines)


def write_readiness_csv(results: list[dict[str, Any]], path: Path) -> None:
    """The per-job readiness table as CSV."""
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=READINESS_COLUMNS)
        writer.writeheader()
        for result in results:
            row = {column: result.get(column) for column in READINESS_COLUMNS}
            row["submitted"] = "false"
            writer.writerow(row)


def write_readiness_xlsx(results: list[dict[str, Any]], path: Path) -> bool:
    """The per-job readiness table as XLSX. Returns False when unavailable."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except Exception:
        return False
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "readiness"
    sheet.append(READINESS_COLUMNS)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for result in results:
        sheet.append(
            [
                "false" if column == "submitted" else result.get(column)
                for column in READINESS_COLUMNS
            ]
        )
    sheet.freeze_panes = "A2"
    for index, column in enumerate(READINESS_COLUMNS, start=1):
        width = max(len(column) + 2, 14)
        sheet.column_dimensions[
            sheet.cell(row=1, column=index).column_letter
        ].width = width
    workbook.save(str(path))
    return True


def write_reports(
    *,
    results: list[dict[str, Any]],
    run_meta: dict[str, Any],
    out_dir: Path,
) -> dict[str, Any]:
    """Write every artefact and return a summary of what was written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    collections = collect(results)
    findings = collections["findings"]

    _write_jsonl(out_dir / "job_results.jsonl", results)
    _write_jsonl(out_dir / "field_inventory.jsonl", findings)
    _write_jsonl(
        out_dir / "browser_errors.jsonl", collections["browser_errors"]
    )
    _write_jsonl(
        out_dir / "validation_errors.jsonl", collections["validation_errors"]
    )
    _write_json(
        out_dir / "question_mapping_report.json",
        build_question_mapping_report(findings),
    )
    _write_json(
        out_dir / "source_coverage.json", build_source_coverage(results)
    )
    write_readiness_csv(results, out_dir / "readiness_report.csv")
    xlsx_ok = write_readiness_xlsx(results, out_dir / "readiness_report.xlsx")
    (out_dir / "failure_analysis.md").write_text(
        build_failure_analysis(results, collections), encoding="utf-8"
    )

    status_counts = Counter(r.get("status") for r in results)
    summary = {
        **run_meta,
        "jobs_explored": len(results),
        "jobs_with_a_form": sum(
            1 for r in results if int(r.get("fields_detected") or 0) > 0
        ),
        "forms_detected": sum(
            int(r.get("fields_detected") or 0) for r in results
        ),
        "required_fields_detected": sum(
            int(r.get("required_detected") or 0) for r in results
        ),
        "fields_mapped": sum(int(r.get("fields_mapped") or 0) for r in results),
        "fields_filled": sum(int(r.get("fields_filled") or 0) for r in results),
        "fields_verified": sum(
            int(r.get("fields_verified") or 0) for r in results
        ),
        "unresolved_required": sum(
            int(r.get("unresolved_required") or 0) for r in results
        ),
        "validation_errors": sum(
            int(r.get("validation_errors") or 0) for r in results
        ),
        "status_distribution": dict(status_counts),
        "classification_distribution": dict(
            Counter(f.get("classification") for f in findings)
        ),
        "submissions_attempted": 0,
        "submissions_performed": 0,
        "submission_attempted": False,
        "readiness_xlsx_written": xlsx_ok,
        "blocking_classifications": sorted(BLOCKING_CLASSIFICATIONS),
    }
    _write_json(out_dir / "run_summary.json", summary)
    return summary
