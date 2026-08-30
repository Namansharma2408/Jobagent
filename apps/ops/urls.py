"""URLs for operational endpoints."""

from __future__ import annotations

from django.urls import path

from . import views

app_name = "ops"

urlpatterns = [
    path("", views.health, name="health"),
]
