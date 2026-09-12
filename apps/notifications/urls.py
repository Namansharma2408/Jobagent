"""URL patterns for the JobAgent notifications app."""

from django.urls import path

from . import views

urlpatterns = [
    # Telegram inbound webhook
    path(
        "webhooks/telegram/",
        views.telegram_webhook,
        name="telegram-webhook",
    ),
]