"""Management API for the job-board engine services."""

from __future__ import annotations

import json

from django.http import JsonResponse

from .boards import base as boards_base
from .page_store import PagesStore


def _board_payload() -> list[dict]:
    # Importing the modules triggers @register_board side effects.
    from .boards import (  # noqa: F401
        ats_board,
        glassdoor,
        indeed,
        linkedin_board,
        wellfound,
    )

    return [
        {"name": name, "class": cls.__name__}
        for name, cls in sorted(boards_base.BOARD_REGISTRY.items())
    ]


def boards_list(request):
    """List registered job-board adapters."""
    return JsonResponse({"boards": _board_payload()})


def pages_list(request):
    """List monitored career pages with their health status."""
    store = PagesStore()
    try:
        pages = [
            {
                "url": row["url"],
                "company": row["company"],
                "platform": row["platform"],
                "enabled": bool(row["enabled"]),
                "status": row["status"],
                "last_checked_at": row["last_checked_at"],
                "last_job_count": row["last_job_count"],
            }
            for row in store.all_pages()
        ]
        summary = store.health_summary()
    finally:
        store.close()
    return JsonResponse({"pages": pages, "health": summary})


def recent_jobs(request):
    """Recently seen jobs across all monitored sources."""
    limit = min(int(request.GET.get("limit", "25") or 25), 100)
    store = PagesStore()
    try:
        jobs = [
            {
                "job_key": seen.job_key,
                "title": seen.title,
                "company": seen.company,
                "url": seen.job_url,
                "first_seen_at": seen.first_seen_at,
                "last_seen_at": seen.last_seen_at,
                "times_seen": seen.times_seen,
                "page_url": seen.page_url,
            }
            for seen in store.recent_jobs(limit=limit)
        ]
    finally:
        store.close()
    return JsonResponse({"jobs": jobs})
