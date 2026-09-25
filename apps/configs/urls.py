"""URLs for config CRUD.

Legacy URL shapes are preserved (``PUT /api/config/search``, ``POST``
+ ``DELETE /api/config/career_pages``, etc.) by dispatching on the HTTP
method inside a single path.
"""

from __future__ import annotations

from django.urls import path

from apps.core.api import dispatch_methods

from . import views

app_name = "configs"

urlpatterns = [
    path(
        "search",
        dispatch_methods(
            {"GET": views.get_search_config, "PUT": views.put_search_config}
        ),
    ),
    path(
        "ats",
        dispatch_methods(
            {"GET": views.get_ats_config, "PUT": views.put_ats_config}
        ),
    ),
    path(
        "profile",
        dispatch_methods(
            {"GET": views.get_profile, "PUT": views.put_profile}
        ),
    ),
    path(
        "career_pages",
        dispatch_methods(
            {
                "GET": views.get_career_pages,
                "POST": views.add_career_page,
                "DELETE": views.delete_career_page,
            }
        ),
    ),
    path(
        "knowledge",
        dispatch_methods(
            {
                "GET": views.get_knowledge,
                "PUT": views.upsert_knowledge,
                "DELETE": views.delete_knowledge,
            }
        ),
    ),
]