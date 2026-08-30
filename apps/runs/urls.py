"""URLs for agent run control."""

from __future__ import annotations

from django.urls import path

from . import views

app_name = "runs"

urlpatterns = [
    path("start", views.run_start, name="start"),
    path("stop", views.run_stop, name="stop"),
    path("status", views.run_status, name="status"),
]
