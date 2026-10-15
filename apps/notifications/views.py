"""Views for the JobAgent notifications app.

Exposes the webhook endpoints for supported communication channels.
"""

from django.urls import path

from .webhook import telegram_webhook


urlpatterns = [
    # Telegram inbound webhook (full path /api/webhooks/telegram/).
    path(
        "telegram/",
        telegram_webhook,
        name="telegram-webhook",
    ),
]