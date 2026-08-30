"""Analytics and log endpoints.

Port of the FastAPI ``/api/summary``, ``/api/applications``,
``/api/outreach/*``, ``/api/errors``, ``/api/logs``, and
``/api/logs/tail`` endpoints over ``data/applied_jobs.json`` and
``data/outreach_log.json``.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from django.http import HttpRequest, JsonResponse
from django.urls import path

from apps.core.api import (
    ApiError,
    api,
    parse_ts,
    query_int,
    query_str,
    read_json_list,
    read_log_tail,
)
from apps.core.errors import explain_error
from apps.core.layout import APPLIED_LOG, LOGS_DIR, OUTREACH_LOG

# statuses that mean the HR contact actually got a message/invite
# (mirrors core/outreach/linkedin_hr.py SUCCESS_STATUSES)
OUTREACH_CONTACTED_STATUSES = ("sent_note", "sent_message", "pending")


def _load_entries() -> list[dict]:
    return read_json_list(APPLIED_LOG)


def _load_outreach_entries() -> list[dict]:
    return read_json_list(OUTREACH_LOG)


@api
def summary(request: HttpRequest) -> JsonResponse:
    entries = _load_entries()
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    status_counts = Counter(e.get("status", "unknown") for e in entries)
    applied_today = sum(
        1
        for e in entries
        if e.get("status") == "applied" and str(e.get("timestamp", "")).startswith(today)
    )
    processed_today = sum(
        1 for e in entries if str(e.get("timestamp", "")).startswith(today)
    )

    trend: dict[str, dict] = defaultdict(lambda: {"applied": 0, "skipped": 0, "failed": 0})
    for e in entries:
        ts = parse_ts(str(e.get("timestamp", "")))
        if not ts:
            continue
        day = ts.astimezone().date().isoformat()
        status = e.get("status", "unknown")
        if status in trend[day]:
            trend[day][status] += 1

    last_14_days = []
    for i in range(13, -1, -1):
        day = (now - timedelta(days=i)).date().isoformat()
        last_14_days.append({"date": day, **trend.get(day, {"applied": 0, "skipped": 0, "failed": 0})})

    by_source = Counter(e.get("application_type", "unknown") for e in entries)

    outreach_entries = _load_outreach_entries()
    o_by_status = Counter(e.get("status", "unknown") for e in outreach_entries)
    o_total_contacted = sum(o_by_status.get(s, 0) for s in OUTREACH_CONTACTED_STATUSES)
    o_texted_today = sum(
        1
        for e in outreach_entries
        if e.get("status") in OUTREACH_CONTACTED_STATUSES
        and str(e.get("timestamp", "")).startswith(today)
    )

    total = len(entries)
    success_rate = round(100 * status_counts.get("applied", 0) / total, 1) if total else 0.0

    config: dict = {}
    from apps.core.layout import CONFIG_DIR

    try:
        config = json.loads((CONFIG_DIR / "search_config.json").read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        pass

    return JsonResponse(
        {
            "total_processed": total,
            "status_counts": dict(status_counts),
            "applied_today": applied_today,
            "processed_today": processed_today,
            "success_rate": success_rate,
            "trend": last_14_days,
            "by_source": dict(by_source),
            "outreach": {
                "total_contacted": o_total_contacted,
                "texted_today": o_texted_today,
                "by_status": dict(o_by_status),
            },
            "config": {
                "keywords": config.get("keywords", []),
                "location": config.get("location", ""),
                "easy_apply_only": config.get("easy_apply_only", False),
                "auto_submit": config.get("auto_submit", False),
                "max_applications_per_run": config.get("max_applications_per_run"),
                "max_pages_per_keyword": config.get("max_pages_per_keyword"),
                "max_agent_steps_per_job": config.get("max_agent_steps_per_job"),
            },
            "generated_at": now.isoformat(),
        }
    )


@api
def applications_view(request: HttpRequest) -> JsonResponse:
    status = query_str(request, "status")
    q = query_str(request, "q")
    limit = query_int(request, "limit", default=200, ge=1, le=2000)

    entries = _load_entries()
    entries.sort(key=lambda e: str(e.get("timestamp", "")), reverse=True)
    result = []
    needle = q.lower() if q else None
    for e in entries:
        if status and e.get("status") != status:
            continue
        if needle:
            haystack = " ".join(str(e.get(k, "")) for k in ("title", "company", "note", "job_id")).lower()
            if needle not in haystack:
                continue
        result.append(e)
        if len(result) >= limit:
            break
    return JsonResponse({"count": len(result), "applications": result})


@api
def outreach_summary(request: HttpRequest) -> JsonResponse:
    entries = _load_outreach_entries()
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    by_status = Counter(e.get("status", "unknown") for e in entries)
    total_contacted = sum(by_status.get(s, 0) for s in OUTREACH_CONTACTED_STATUSES)
    texted_today = sum(
        1
        for e in entries
        if e.get("status") in OUTREACH_CONTACTED_STATUSES
        and str(e.get("timestamp", "")).startswith(today)
    )

    per_company = Counter(
        (e.get("company") or "unknown")
        for e in entries
        if e.get("status") in OUTREACH_CONTACTED_STATUSES
    )
    top_companies = [
        {"company": company, "count": count}
        for company, count in per_company.most_common(10)
    ]

    trend: dict[str, dict] = defaultdict(lambda: {"texted": 0})
    for e in entries:
        if e.get("status") not in OUTREACH_CONTACTED_STATUSES:
            continue
        ts = parse_ts(str(e.get("timestamp", "")))
        if not ts:
            continue
        trend[ts.astimezone().date().isoformat()]["texted"] += 1

    # entries are bucketed by their LOCAL date (ts.astimezone()), so the
    # day labels must be generated from local time as well.
    local_now = now.astimezone()
    last_14_days = []
    for i in range(13, -1, -1):
        day = (local_now - timedelta(days=i)).date().isoformat()
        last_14_days.append({"date": day, **trend.get(day, {"texted": 0})})

    return JsonResponse(
        {
            "total_contacted": total_contacted,
            "total_attempts": len(entries),
            "texted_today": texted_today,
            "by_status": dict(by_status),
            "top_companies": top_companies,
            "trend": last_14_days,
            "generated_at": now.isoformat(),
        }
    )


@api
def outreach_contacts(request: HttpRequest) -> JsonResponse:
    status = query_str(request, "status")
    q = query_str(request, "q")
    limit = query_int(request, "limit", default=200, ge=1, le=1000)

    entries = _load_outreach_entries()
    entries.sort(key=lambda e: str(e.get("timestamp", "")), reverse=True)
    needle = q.lower() if q else None
    result = []
    for e in entries:
        if status and e.get("status") != status:
            continue
        if needle:
            haystack = " ".join(str(e.get(k, "")) for k in ("name", "company", "profile_url")).lower()
            if needle not in haystack:
                continue
        result.append(e)
        if len(result) >= limit:
            break
    return JsonResponse({"count": len(result), "contacts": result})


@api
def errors_view(request: HttpRequest) -> JsonResponse:
    limit = query_int(request, "limit", default=100, ge=1, le=500)

    entries = _load_entries()
    failed = [e for e in entries if e.get("status") == "failed"]
    skipped_with_notes = [
        e
        for e in entries
        if e.get("status") == "skipped"
        and e.get("note")
        and "easy apply not available" not in str(e.get("note", "")).lower()
    ]
    merged = sorted(failed + skipped_with_notes, key=lambda x: str(x.get("timestamp", "")), reverse=True)[
        :limit
    ]
    out = []
    for e in merged:
        info = explain_error(str(e.get("note", "")))
        out.append(
            {
                "job_id": e.get("job_id"),
                "title": e.get("title"),
                "company": e.get("company"),
                "status": e.get("status"),
                "note": e.get("note"),
                "timestamp": e.get("timestamp"),
                "application_url": e.get("application_url"),
                **info,
            }
        )
    severity_counts = Counter(o["severity"] for o in out)
    return JsonResponse(
        {"count": len(out), "severity_counts": dict(severity_counts), "errors": out}
    )


@api
def list_logs(request: HttpRequest) -> JsonResponse:
    if not LOGS_DIR.exists():
        return JsonResponse({"logs": []})
    files = sorted(LOGS_DIR.glob("run_*.log"), reverse=True)

    def iso_mtime(f) -> str:
        return datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc).isoformat()

    return JsonResponse(
        {
            "logs": [
                {"name": f.name, "size_bytes": f.stat().st_size, "modified": iso_mtime(f)}
                for f in files[:50]
            ]
        }
    )


@api
def tail_log(request: HttpRequest) -> JsonResponse:
    name = query_str(request, "name")
    lines = query_int(request, "lines", default=300, ge=10, le=2000)

    if name:
        safe = name.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
        path = LOGS_DIR / safe
        if not path.exists() or path.parent != LOGS_DIR:
            raise ApiError("log file not found", status=404)
    else:
        files = sorted(LOGS_DIR.glob("run_*.log"), reverse=True) if LOGS_DIR.exists() else []
        if not files:
            return JsonResponse({"file": None, "lines": [], "error_lines": []})
        path = files[0]

    try:
        tail, error_lines = read_log_tail(path, lines, error_scan_limit=3000, max_error_lines=100)
    except OSError as exc:
        raise ApiError(str(exc), status=500)

    total_lines = len(path.read_text(encoding="utf-8", errors="replace").splitlines())
    return JsonResponse(
        {
            "file": path.name,
            "total_lines": total_lines,
            "lines": tail,
            "error_lines": error_lines,
        }
    )


urlpatterns = [
    path("summary", summary),
    path("applications", applications_view),
    path("outreach/summary", outreach_summary),
    path("outreach/contacts", outreach_contacts),
    path("errors", errors_view),
    path("logs", list_logs),
    path("logs/tail", tail_log),
]
