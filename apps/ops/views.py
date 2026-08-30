"""Operational views: health probe."""

from __future__ import annotations

from django.db import connection
from django.http import JsonResponse


def health(request):
    """Liveness/readiness probe over the shared SQLite database."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok"})
