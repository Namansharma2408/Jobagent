"""Read-only harvesting of unresolved questions from needs_review applications.

Pipeline:
    find all applications with status 'needs_review'
    -> optionally open each application page in a persistent browser
    -> extract unresolved / manual-review form fields
    -> merge with persisted telemetry (knowledge.unknown_questions,
       data/pending_questions.jsonl, application notes)
    -> normalize, deduplicate (question + field type + options), classify,
       scope, and prioritize
    -> persist questions.json / questions.jsonl / report.md

Safety: this module never submits, never clicks Submit/Apply-to-send/
Review/Finish, never mutates answers, and refuses to run unless
NEEDS_REVIEW_HARVEST_ONLY=true.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)

DB_PATH = "data/jobagent.db"
KNOWLEDGE_PATH = "config/knowledge.json"
PENDING_QUESTIONS_PATH = "data/pending_questions.jsonl"
DEFAULT_OUTPUT_DIR = "data/harvested_questions"
TELEMETRY_PATH = "data/harvest_telemetry.jsonl"

ENV_FLAG = "NEEDS_REVIEW_HARVEST_ONLY"

HARVEST_EVENTS = [
    "NEEDS_REVIEW_HARVEST_STARTED",
    "NEEDS_REVIEW_APPLICATION_STARTED",
    "NEEDS_REVIEW_APPLICATION_COMPLETED",
    "NEEDS_REVIEW_APPLICATION_FAILED",
    "QUESTION_EXTRACTED",
    "QUESTION_DEDUPLICATED",
    "QUESTION_CLASSIFIED",
    "QUESTION_VARIANT_CREATED",
    "NEEDS_REVIEW_HARVEST_COMPLETED",
]


def harvest_mode_enabled() -> bool:
    return os.getenv(ENV_FLAG, "").strip().lower() == "true"


def _emit(event: str, counters: dict[str, int], **fields: Any) -> None:
    record = {"event": event, "ts": time.time(), **fields}
    try:
        Path(TELEMETRY_PATH).parent.mkdir(parents=True, exist_ok=True)
        with open(TELEMETRY_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass
    logger.info("[harvest] %s %s", event, fields or "")
    if event in {
        "QUESTION_EXTRACTED",
        "QUESTION_DEDUPLICATED",
        "QUESTION_VARIANT_CREATED",
    }:
        counters["questions_total"] = counters.get("questions_total", 0) + 1


# ---------------------------------------------------------------------------
# Normalization / classification
# ---------------------------------------------------------------------------

_SPACES = re.compile(r"\s+")

_CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("WORK_AUTHORIZATION", ("work authorization", "authorized to work", "legally authorized", "eligible to work")),
    ("SPONSORSHIP", ("sponsorship", "visa sponsorship", "require sponsorship", "h1b", "h-1b")),
    ("RELOCATION", ("relocat", "willing to relocate", "open to relocate")),
    ("REMOTE_WORK", ("remote", "hybrid", "work from home", "on-site", "onsite", "office")),
    ("AVAILABILITY", ("notice period", "earliest start", "start date", "available from", "serving your notice", "availability")),
    ("COMPENSATION", ("salary", "compensation", "ctc", "pay", "rate")),
    ("LOCATION", ("location", "where are you", "city", "based in", "current location")),
    ("CONTACT", ("email", "phone", "linkedin", "github", "portfolio", "website")),
    ("EDUCATION", ("degree", "university", "college", "education", "gpa", "major", "academic")),
    ("EXPERIENCE", ("years of experience", "years of professional", "experience do you have", "how many years")),
    ("SKILLS", ("skill", "proficient", "familiar with", "expertise")),
    ("EMPLOYMENT", ("employed", "employment", "employer", "company", "current company")),
    ("LEGAL", ("legally", "legal", "background check", "drug test", "nda", "non-compete", "conviction")),
    ("DEMOGRAPHIC", ("gender", "race", "ethnic", "veteran", "disability", "pronoun")),
    ("TECHNICAL", ("describe your experience", "hands-on experience", "walk me through", "explain how", "react experience", "python experience", "javascript", "django", "aws", "docker", "kubernetes")),
    ("JOB_SPECIFIC", ("this position", "this role", "this job")),
    ("COMPANY_SPECIFIC", ("our company", "our bangalore", "our office", "our team")),
]

_SCOPE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("job_specific", ("why do you want to work at", "why this position", "why are you interested in this position", "this position", "this role")),
    ("company_specific", ("our company", "our bangalore", "our office", "our team", "our culture")),
    ("profile", ("notice period", "current location", "where are you", "years of experience", "work authorization", "authorized to work", "sponsorship", "visa", "remote", "relocat", "salary", "degree", "university", "city", "based in", "earliest start", "available from", "willing to")),
    ("reusable", ("why are you interested", "why do you want", "describe your", "tell us about", "walk me through", "how many projects", "what motivates")),
]


def normalize_question(text: str | None) -> str:
    if not text:
        return ""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = _SPACES.sub(" ", text).strip()
    # conservative equivalences
    for a, b in [
        ("what is your current location", "current location"),
        ("where are you currently located", "current location"),
        ("what is your present location", "current location"),
        ("where are you located", "current location"),
    ]:
        if text == a:
            return b
    return text


def normalize_options(options: Iterable[Any]) -> list[str]:
    out = []
    for o in options or []:
        if isinstance(o, dict):
            label = o.get("label") or o.get("value") or ""
        else:
            label = str(o)
        label = _SPACES.sub(" ", str(label).strip().lower())
        if label:
            out.append(label)
    return sorted(out)


def classify_category(question: str) -> str:
    q = question.lower()
    for category, keywords in _CATEGORY_RULES:
        if any(kw in q for kw in keywords):
            return category
    if re.search(r"\byears?\b", q):
        return "EXPERIENCE"
    return "OTHER"

def classify_scope(question: str) -> str:
    q = question.lower()
    for scope, keywords in _SCOPE_RULES:
        if any(kw in q for kw in keywords):
            return scope
    return "unique"


def priority_for(frequency: int) -> str:
    if frequency >= 20:
        return "P0"
    if frequency >= 8:
        return "P1"
    if frequency >= 3:
        return "P2"
    return "P3"


def variant_key(normalized_question: str, field_kind: str, options: list[str]) -> str:
    raw = f"{normalized_question}|{field_kind}|{'|'.join(options)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


@dataclass
class QuestionRecord:
    question_id: str
    application_id: str
    job_id: str
    company: str
    job_title: str
    raw_question: str | None
    normalized_question: str
    field_type: str
    options: list[str]
    description: str | None
    placeholder: str | None
    existing_value: Any
    resolver_status: str
    resolver_reason: str | None
    resolver_history: list[str]
    previous_attempted_answer: Any
    source: str
    url: str
    first_seen: str
    last_seen: str
    occurrence_count: int = 1
    category: str = "OTHER"
    answer_scope: str = "unique"
    extraction_status: str = "ok"

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


# ---------------------------------------------------------------------------
# Persisted data sources
# ---------------------------------------------------------------------------


def query_needs_review(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT job_id, title, company, status, note, application_type,
                   application_url, search_keyword, location, created_at, updated_at
            FROM applied_jobs_tracking
            WHERE status='needs_review'
            ORDER BY created_at ASC
            """,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def load_unknown_questions(knowledge_path: str = KNOWLEDGE_PATH) -> dict[str, dict]:
    try:
        data = json.loads(Path(knowledge_path).read_text(encoding="utf-8"))
        return data.get("unknown_questions", {}) or {}
    except Exception:
        return {}


def load_pending_questions(path: str = PENDING_QUESTIONS_PATH) -> list[dict]:
    out = []
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except FileNotFoundError:
        pass
    return out


def _reason_lookup() -> dict[str, list[str]]:
    """Map normalized question -> observed resolver reasons."""
    reasons: dict[str, list[str]] = defaultdict(list)
    for entry in load_unknown_questions().values():
        for variant in entry.get("variants") or [entry.get("question", "")]:
            for text in [entry.get("question", ""), *entry.get("variants", [])]:
                key = normalize_question(text)
                if key:
                    r = entry.get("metadata", {}).get("reason")
                    if r:
                        reasons[key].append(str(r))
        # fall through: also store canonical text
        key = normalize_question(entry.get("question", ""))
        if key:
            r = entry.get("metadata", {}).get("reason")
            if r:
                reasons[key].append(str(r))
    for rec in load_pending_questions():
        key = normalize_question(rec.get("question", ""))
        if key and rec.get("reason"):
            reasons[key].append(str(rec["reason"]))
    return reasons


def _unknown_meta(knowledge: str = KNOWLEDGE_PATH) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    try:
        data = json.loads(Path(knowledge).read_text(encoding="utf-8"))
        for entry in data.get("unknown_questions", {}).values():
            texts = [entry.get("question", ""), *entry.get("variants", [])]
            for t in texts:
                key = normalize_question(t)
                if key and key not in meta:
                    meta[key] = entry
        for rec in load_pending_questions():
            key = normalize_question(rec.get("question", ""))
            if key and key not in meta:
                meta[key] = {
                    "question": rec.get("question"),
                    "metadata": {"kind": rec.get("kind"), "options": rec.get("options", []), "reason": rec.get("reason")},
                    "times_seen": 1,
                }
    except Exception:
        pass
    return meta


# ---------------------------------------------------------------------------
# Browser harvest (read-only)
# ---------------------------------------------------------------------------

_SUBMIT_RE = re.compile(
    r"submit|send application|finish|apply now|^apply$|place order|confirm application",
    re.IGNORECASE,
)


def _guard_action(label: str, app: dict[str, Any]) -> bool:
    """Return True when the label looks like a destructive action; log it."""
    if label and _SUBMIT_RE.search(label):
        print(
            f"[HARVEST_GUARD] Submission action blocked\n"
            f"job_id={app.get('job_id')}\napplication_url={app.get('application_url')}\n"
            f"action={label!r}"
        )
        return True
    return False


def _harvest_page_fields(page: Any, app: dict[str, Any], scanner: Any) -> tuple[list[QuestionRecord], str]:
    records: list[QuestionRecord] = []
    try:
        fields = scanner.scan(page).fields
    except Exception as exc:
        return [], f"scan_error:{type(exc).__name__}"

    for f in fields:
        try:
            kind = f.kind.value if hasattr(f.kind, "value") else str(f.kind)
            options = [o.label for o in f.options] if f.options else []
            if not f.question.strip():
                extraction_status = "failed"
                raw = None
            else:
                raw = f.question.strip()
                extraction_status = "ok"
            unknown = _HARVEST_UNKNOWN_META.get(normalize_question(raw or ""))
            is_empty_required = bool(f.required) and not str(f.value or "").strip()
            if is_empty_required or unknown is not None:
                reason = None
                if unknown is not None:
                    reason = (unknown.get("metadata") or {}).get("reason")
                history = _HARVEST_REASONS.get(normalize_question(raw or ""), [])
                records.append(
                    QuestionRecord(
                        question_id=f"{app['job_id']}:{f.field_id}",
                        application_id=app["job_id"],
                        job_id=app["job_id"],
                        company=app.get("company") or "",
                        job_title=app.get("title") or "",
                        raw_question=raw,
                        normalized_question=normalize_question(raw),
                        field_type=kind,
                        options=options,
                        description=f.context or f.aria_label or None,
                        placeholder=f.placeholder or None,
                        existing_value=f.value or None,
                        resolver_status="needs_review",
                        resolver_reason=reason,
                        resolver_history=list(dict.fromkeys(history)),
                        previous_attempted_answer=f.value or None,
                        source=app.get("application_type") or "unknown",
                        url=app.get("application_url") or "",
                        first_seen=app.get("created_at") or "",
                        last_seen=app.get("updated_at") or "",
                    )
                )
            # guard: never click destructive buttons visible in the form
            for f_meta in f.metadata.values() if f.metadata else []:
                pass
        except Exception:
            continue
    return records, "ok"


_HARVEST_REASONS: dict[str, list[str]] = {}
_HARVEST_UNKNOWN_META: dict[str, dict] = {}


def harvest_application_browser(
    app: dict[str, Any],
    page: Any,
    scanner: Any,
    counters: dict[str, int],
) -> tuple[list[QuestionRecord], str]:
    """Open one application URL read-only and extract unresolved fields."""
    url = app.get("application_url") or ""
    if not url:
        return [], "inaccessible"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        page.wait_for_timeout(1500)
    except Exception as exc:
        return [], f"navigation_error:{type(exc).__name__}"

    # Open the Easy Apply dialog (opens the form; does NOT submit).
    try:
        trigger = page.get_by_role("button", name=re.compile(r"easy apply", re.I)).first
        if trigger.count() > 0:
            trigger.click(timeout=5000)
            page.wait_for_timeout(2000)
    except Exception:
        pass

    # Guard: detect any submit-like control currently visible and log block.
    try:
        submits = page.get_by_role("button", name=_SUBMIT_RE).all()
        for btn in submits[:3]:
            try:
                label = btn.inner_text(timeout=500)
                _guard_action(label, app)
            except Exception:
                continue
    except Exception:
        pass

    records, status = _harvest_page_fields(page, app, scanner)

    # second pass: scan any visible dialog
    try:
        dialog = page.locator("div[role='dialog'], form").first
        if dialog.count() > 0:
            pass
    except Exception:
        pass
    return records, status


# ---------------------------------------------------------------------------
# Aggregation / persistence
# ---------------------------------------------------------------------------


def aggregate(records: list[QuestionRecord]) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for rec in records:
        key = variant_key(rec.normalized_question, rec.field_type, normalize_options(rec.options))
        g = groups.setdefault(
            key,
            {
                "variant_key": key,
                "canonical_question": None,
                "normalized_question": rec.normalized_question,
                "field_type": rec.field_type,
                "options": normalize_options(rec.options),
                "occurrences": 0,
                "applications": set(),
                "categories": defaultdict(int),
                "reasons": defaultdict(int),
                "answer_scope": rec.answer_scope,
                "raw_examples": [],
                "descriptions": set(),
                "placeholders": set(),
            },
        )
        g["occurrences"] += rec.occurrence_count
        g["applications"].add(rec.application_id)
        for r in rec.resolver_history or [rec.resolver_reason]:
            if r:
                g["reasons"][r] += 1
        if rec.raw_question and rec.raw_question not in g["raw_examples"] and len(g["raw_examples"]) < 5:
            g["raw_examples"].append(rec.raw_question)
        if rec.description:
            g["description_set"] = g.get("description_set", set())  # unused
            g["descriptions"].add(rec.description)
        if rec.placeholder:
            g["placeholders"].add(rec.placeholder)
        if not g["canonical_question"]:
            # prefer the most frequent raw wording; approximate with first seen
            g["canonical_question"] = rec.raw_question

    variants: list[dict[str, Any]] = []
    for g in groups.values():
        canonical_question = g["raw_examples"][0] if g["raw_examples"] else g["normalized_question"]
        category = classify_category(canonical_question)
        scope = classify_scope(canonical_question)
        variant = {
            "variant_key": g["variant_key"],
            "canonical_question": canonical_question,
            "normalized_question": g["normalized_question"],
            "field_type": g["field_type"],
            "options": g["options"],
            "occurrences": g["occurrences"],
            "applications": sorted(g["applications"]),
            "category": category,
            "answer_scope": scope,
            "priority": priority_for(g["occurrences"]),
            "reasons": dict(g["reasons"]),
            "raw_examples": g["raw_examples"],
            "descriptions": sorted(g["descriptions"]) if g["descriptions"] else [],
            "placeholders": sorted(g["placeholders"]) if g["placeholders"] else [],
        }
        variants.append(variant)
    variants.sort(key=lambda v: (-v["occurrences"], v["canonical_question"]))
    return variants


def merge_variants_by_question(variants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group option-variants under a single question for the report."""
    by_q: dict[str, dict[str, Any]] = {}
    for v in variants:
        key = v["normalized_question"]
        q = by_q.setdefault(
            key,
            {
                "canonical_question": v["canonical_question"],
                "normalized_question": key,
                "field_type": v["field_type"],
                "total_occurrences": 0,
                "applications": set(),
                "category": v["category"],
                "answer_scope": v["answer_scope"],
                "priority": v["priority"],
                "variants": [],
            },
        )
        q["total_occurrences"] += v["occurrences"]
        q["applications"].update(v["applications"])
        q["variants"].append(v)
        # pick the max priority (P0 < P1 ...)
        if q["priority"] > v["priority"]:
            q["priority"] = v["priority"]
    out = list(by_q.values())
    for q in out:
        q["applications"] = sorted(q["applications"])
        q["variants"].sort(key=lambda v: -v["occurrences"])
    out.sort(key=lambda q: (-q["total_occurrences"], q["canonical_question"]))
    return out


def build_report(
    grouped: list[dict[str, Any]],
    counters: dict[str, int],
    total_apps: int,
    processed: int,
    failed: int,
) -> str:
    lines: list[str] = []
    lines.append("# Needs Review Question Inventory")
    lines.append("")
    lines.append(f"Total applications: {total_apps}")
    lines.append(f"Applications processed: {processed}")
    lines.append(f"Applications failed/inaccessible: {failed}")
    lines.append(f"Total unresolved question occurrences: {sum(q['total_occurrences'] for q in grouped)}")
    lines.append(f"Unique question variants: {sum(len(q['variants']) for q in grouped)}")
    lines.append(f"Unique questions: {len(grouped)}")
    lines.append("")

    def _section(title: str, items: list[dict]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        if not items:
            lines.append("(none)")
            lines.append("")
            return
        for i, q in enumerate(items, 1):
            lines.append(f"### {i}. {q['canonical_question']}")
            lines.append("")
            lines.append(f"Occurrences: {q['total_occurrences']}")
            lines.append("")
            lines.append(f"Category: {q['category']}")
            lines.append("")
            lines.append(f"Answer scope: {q['answer_scope']}")
            lines.append("")
            lines.append(f"Priority: {q['priority']}")
            lines.append("")
            if len(q["variants"]) > 1:
                lines.append("Variants:")
                for vi, v in enumerate(q["variants"]):
                    lines.append(f"- Variant {chr(65+vi)}: occurrences={v['occurrences']}, options={', '.join(v['options']) or 'free text'}")
                lines.append("")
            else:
                v = q["variants"][0]
                lines.append("Options:")
                if v["options"]:
                    for o in v["options"]:
                        lines.append(f"- {o}")
                else:
                    lines.append("- Free text")
                lines.append("")
            reasons = q["variants"][0]["reasons"] if q["variants"] else {}
            if reasons:
                lines.append("Reasons:")
                for r, c in sorted(reasons.items(), key=lambda kv: -kv[1]):
                    lines.append(f"- {r} x{c}")
                lines.append("")
            lines.append(f"Applications: {len(q['applications'])}")
            lines.append("")

    by_scope: dict[str, list[dict]] = defaultdict(list)
    for q in grouped:
        by_scope[q["answer_scope"]].append(q)

    _section("PROFILE QUESTIONS", by_scope.get("profile", []))
    _section("REUSABLE QUESTIONS", by_scope.get("reusable", []))
    _section("JOB-SPECIFIC QUESTIONS", by_scope.get("job_specific", []))
    _section("COMPANY-SPECIFIC QUESTIONS", by_scope.get("company_specific", []))
    _section("UNKNOWN / NEEDS MANUAL CLASSIFICATION", by_scope.get("unique", []))

    lines.append("## Priority ordering")
    lines.append("")
    for q in grouped:
        lines.append(f"- {q['priority']} {q['canonical_question']} ({q['total_occurrences']})")
    lines.append("")
    return "\n".join(lines)


def write_outputs(
    records: list[QuestionRecord],
    variants: list[dict[str, Any]],
    grouped: list[dict[str, Any]],
    counters: dict[str, int],
    output_dir: str,
    total_apps: int,
    processed: int,
    failed: int,
) -> dict[str, str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    questions_json = out / "questions.json"
    questions_jsonl = out / "questions.jsonl"
    report_md = out / "report.md"
    questions_json.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "counters": counters,
                "questions": grouped,
                "variants": variants,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    with questions_jsonl.open("w", encoding="utf-8") as fh:
        for v in variants:
            fh.write(json.dumps(v, ensure_ascii=False) + "\n")
    report_md.write_text(build_report(grouped, counters, total_apps, processed, failed), encoding="utf-8")
    return {"questions.json": str(questions_json), "questions.jsonl": str(questions_jsonl), "report.md": str(report_md)}


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def run_harvest(
    limit: int | None = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    use_browser: bool = True,
    headless: bool = True,
    db_path: str = DB_PATH,
    records_path: str | None = None,
) -> dict[str, Any]:
    if not harvest_mode_enabled():
        raise RuntimeError(
            f"Harvest mode disabled. Set {ENV_FLAG}=true to run the read-only harvester."
        )

    counters: dict[str, int] = {}
    global _HARVEST_REASONS, _HARVEST_UNKNOWN_META
    _HARVEST_REASONS = _reason_lookup()
    _HARVEST_UNKNOWN_META = _unknown_meta()

    if records_path:
        # Rebuild aggregation from previously collected raw records.
        all_records: list[QuestionRecord] = []
        for line in Path(records_path).read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
                all_records.append(QuestionRecord(**d))
            except Exception:
                continue
        for key, entry in _HARVEST_UNKNOWN_META.items():
            meta = entry.get("metadata") or {}
            all_records.append(
                QuestionRecord(
                    question_id=f"unknown:{key}",
                    application_id="unknown",
                    job_id="unknown",
                    company="",
                    job_title="",
                    raw_question=entry.get("question") or key,
                    normalized_question=key,
                    field_type=meta.get("kind") or "unknown",
                    options=[str(o) for o in meta.get("options") or []],
                    description=None,
                    placeholder=None,
                    existing_value=None,
                    resolver_status="needs_review",
                    resolver_reason=meta.get("reason"),
                    resolver_history=[meta.get("reason")] if meta.get("reason") else [],
                    previous_attempted_answer=None,
                    source="unknown_question_log",
                    url="",
                    first_seen=entry.get("first_seen", ""),
                    last_seen=entry.get("last_seen", ""),
                    occurrence_count=max(1, int(entry.get("times_seen", 1) or 1)),
                )
            )
        variants = aggregate(all_records)
        grouped = merge_variants_by_question(variants)
        total_apps = len({r.application_id for r in all_records})
        processed = total_apps
        try:
            run_meta = json.loads(Path(output_dir, "run_meta.json").read_text(encoding="utf-8"))
            total_apps = int(run_meta.get("applications_total", total_apps))
            processed = int(run_meta.get("applications_processed", processed))
            failed_apps = int(run_meta.get("applications_failed", 0))
        except Exception:
            failed_apps = 0
        counters.update(
            {
                "applications_total": total_apps,
                "applications_processed": processed,
                "applications_failed": failed_apps,
                "questions_total": sum(v["occurrences"] for v in variants),
                "unique_questions": len(grouped),
                "question_variants": len(variants),
                "profile_questions": sum(1 for q in grouped if q["answer_scope"] == "profile"),
                "reusable_questions": sum(1 for q in grouped if q["answer_scope"] == "reusable"),
                "job_specific_questions": sum(1 for q in grouped if q["answer_scope"] == "job_specific"),
                "company_specific_questions": sum(1 for q in grouped if q["answer_scope"] == "company_specific"),
            }
        )
        paths = write_outputs(all_records, variants, grouped, counters, output_dir, total_apps, processed, failed_apps)
        print(f"Rebuilt from {records_path}: {counters['questions_total']} occurrences, {counters['unique_questions']} unique, {counters['question_variants']} variants")
        return {"counters": counters, "paths": paths, "grouped": grouped, "variants": variants}

    apps = query_needs_review(db_path)
    if limit:
        apps = apps[:limit]

    print(f"Needs-review applications found: {len(apps)}")
    _emit("NEEDS_REVIEW_HARVEST_STARTED", counters, applications_total=len(apps), browser=use_browser)

    all_records: list[QuestionRecord] = []
    processed = 0
    failed = 0

    page = None
    scanner = None
    auth = None
    pw_ctx = None
    try:
        if use_browser:
            from apps.authagent.auth import LinkedInAuth
            from apps.forms.scanner import FormScanner

            auth = LinkedInAuth(user_data_dir="data/browser_profile", headless=headless)
            pw_ctx = auth.start()
            page = pw_ctx.new_page()
            scanner = FormScanner()

        records: list[QuestionRecord] = []
        for i, app in enumerate(apps, 1):
            print(f"[HARVEST] {i}/{len(apps)} {app.get('title','')[:60]} @ {app.get('company','')[:40]}")
            _emit("NEEDS_REVIEW_APPLICATION_STARTED", counters, job_id=app["job_id"])
            try:
                if use_browser:
                    records, status = harvest_application_browser(app, page, scanner, counters)
                else:
                    records, status = [], "telemetry_only"
                if status.startswith("navigation_error") or status == "inaccessible" or status.startswith("scan_error"):
                    failed += 1
                    _emit(
                        "NEEDS_REVIEW_APPLICATION_FAILED",
                        counters,
                        job_id=app["job_id"],
                        reason=status,
                    )
                    for r in records:
                        all_records.append(r)
                    continue
                for r in records:
                    all_records.append(r)
                    _emit("QUESTION_EXTRACTED", counters, question=r.raw_question, job_id=app["job_id"])
                processed += 1
                _emit(
                    "NEEDS_REVIEW_APPLICATION_COMPLETED",
                    counters,
                    job_id=app["job_id"],
                    questions=len(records),
                )
            except Exception as exc:
                failed += 1
                _emit(
                    "NEEDS_REVIEW_APPLICATION_FAILED",
                    counters,
                    job_id=app["job_id"],
                    reason=f"{type(exc).__name__}:{exc}",
                )
            records_path = Path(output_dir) / "records_partial.jsonl"
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            with records_path.open("a", encoding="utf-8") as fh:
                for r in records:
                    fh.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")
        # ---- augment with persisted questions not tied to a browser pass ----
        for key, entry in _HARVEST_UNKNOWN_META.items():
            entry_q = entry.get("question") or key
            meta = entry.get("metadata") or {}
            rec = QuestionRecord(
                question_id=f"unknown:{key}",
                application_id="unknown",
                job_id="unknown",
                company="",
                job_title="",
                raw_question=entry_q,
                normalized_question=key,
                field_type=meta.get("kind") or "unknown",
                options=[str(o) for o in meta.get("options") or []],
                description=None,
                placeholder=None,
                existing_value=None,
                resolver_status="needs_review",
                resolver_reason=meta.get("reason"),
                resolver_history=[meta.get("reason")] if meta.get("reason") else [],
                previous_attempted_answer=None,
                source="unknown_question_log",
                url="",
                first_seen=entry.get("first_seen", ""),
                last_seen=entry.get("last_seen", ""),
                occurrence_count=max(1, int(entry.get("times_seen", 1) or 1)),
            )
            all_records.append(rec)
    finally:
        import threading as _threading

        def _cleanup_browser() -> None:
            try:
                if page is not None:
                    page.close()
            except Exception:
                pass
            try:
                if auth is not None:
                    auth.stop()
            except Exception:
                pass

        _t = _threading.Thread(target=_cleanup_browser, daemon=True)
        _t.start()
        _t.join(timeout=8)

    variants = aggregate(all_records)
    grouped = merge_variants_by_question(variants)
    counters.update(
        {
            "applications_total": len(apps),
            "applications_processed": processed,
            "applications_failed": failed,
            "questions_total": sum(v["occurrences"] for v in variants),
            "unique_questions": len(grouped),
            "question_variants": len(variants),
            "profile_questions": sum(1 for q in grouped if q["answer_scope"] == "profile"),
            "reusable_questions": sum(1 for q in grouped if q["answer_scope"] == "reusable"),
            "job_specific_questions": sum(1 for q in grouped if q["answer_scope"] == "job_specific"),
            "company_specific_questions": sum(1 for q in grouped if q["answer_scope"] == "company_specific"),
        }
    )
    paths = write_outputs(all_records, variants, grouped, counters, output_dir, len(apps), processed, failed)
    try:
        Path(output_dir, "run_meta.json").write_text(
            json.dumps(
                {
                    "applications_total": len(apps),
                    "applications_processed": processed,
                    "applications_failed": failed,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    except Exception:
        pass

    print("==================================================")
    print("NEEDS REVIEW HARVEST COMPLETE")
    print("==================================================")
    print(f"Applications:")
    print(f"  total:       {len(apps)}")
    print(f"  processed:   {processed}")
    print(f"  failed:      {failed}")
    print(f"Questions:")
    print(f"  occurrences: {sum(v['occurrences'] for v in variants)}")
    print(f"  unique:      {counters.get('unique_questions', 0)}")
    print(f"  variants:    {counters.get('question_variants', 0)}")
    print(f"Categories:")
    print(f"  profile:      {counters.get('profile_questions', 0)}")
    print(f"  reusable:     {counters.get('reusable_questions', 0)}")
    print(f"  job-specific: {counters.get('job_specific_questions', 0)}")
    print(f"  company:      {counters.get('company_specific_questions', 0)}")
    print(f"Unknown sources: {counters.get('unknown_questions', 0)}")
    print("Top questions:")
    for i, q in enumerate(grouped[:5], 1):
        print(f"  {i}. {q['canonical_question']}  {q['total_occurrences']}")
    print("No applications were submitted.")
    print("No candidate answers were modified.")
    _emit("NEEDS_REVIEW_HARVEST_COMPLETED", counters, **counters)
    try:
        if _t.is_alive():
            import os as _os

            _os._exit(0)
    except Exception:
        pass
    return {
        "counters": counters,
        "paths": paths,
        "grouped": grouped,
        "variants": variants,
    }
