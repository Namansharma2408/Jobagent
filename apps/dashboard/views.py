"""Dashboard UI pages, rendered with the project Jinja2 environment."""

from __future__ import annotations

from django.shortcuts import render


def home(request):
    """Single-page dashboard: server-rendered shell, JSON APIs for data."""
    return render(request, "dashboard/index.jinja2", {
        "page": "home",
    })
