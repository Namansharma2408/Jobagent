"""Root URL configuration.

``/admin/`` is the built-in Django dashboard for all JobAgent data.
The legacy FastAPI REST surface is preserved under ``/api/...`` via the
modular apps; ``/`` serves the Jinja2-rendered dashboard UI.
"""

from django.contrib import admin
from django.urls import include, path

from apps.dashboard import views as dashboard_views

urlpatterns = [
    path("admin/", admin.site.urls),
    # Ported REST API (legacy URL shapes preserved)
    path("api/run/", include("apps.runs.urls")),
    path("api/config/", include("apps.configs.urls")),
    # Legacy FastAPI served /api/questions WITHOUT a trailing slash; a
    # second mount avoids APPEND_SLASH 301s that would turn API POSTs
    # into GETs on redirect-following clients.
    path("api/questions", include("apps.questions.urls_api")),
    path("api/questions/", include("apps.questions.urls_api")),
    path("api/", include("apps.analytics.urls")),
    path("api/health", include("apps.ops.urls")),
    # Engine service management APIs
    path("api/boards/", include("apps.jobboards.urls")),
    path("api/knowledge/", include("apps.knowledge.urls")),
    # Twilio WhatsApp human-in-the-loop
    path("api/webhooks/", include("apps.notifications.urls")),
    # Jinja2-rendered UI
    path("", dashboard_views.home, name="home"),
]
