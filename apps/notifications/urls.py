"""URL patterns for the JobAgent notifications app."""

from django.urls import path

from . import views

urlpatterns = [
    # Telegram inbound webhook (mounted at /api/webhooks/ in root urls,
    # so the full path is /api/webhooks/telegram/).
    path(
        "telegram/",
        views.telegram_webhook,
        name="telegram-webhook",
    ),
]