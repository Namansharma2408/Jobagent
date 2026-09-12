"""Management command to delete the Telegram webhook.

Usage:
    python manage.py delete_telegram_webhook

Deletes the currently configured webhook, allowing the bot
to fall back to long polling getUpdates for development.
"""

from django.core.management.base import BaseCommand
from apps.notifications.telegram_client import delete_webhook, telegram_configured


class Command(BaseCommand):
    help = "Delete the current Telegram webhook"

    def handle(self, *args, **options):
        if not telegram_configured():
            self.stderr.write(
                "Telegram not configured. Set TELEGRAM_BOT_TOKEN and "
                "TELEGRAM_WEBHOOK_SECRET.\n"
            )
            return

        self.stdout.write("Deleting Telegram webhook...\n")

        try:
            result = delete_webhook()
            if result.get("ok"):
                self.stdout.write(
                    self.style.SUCCESS("✓ Webhook deleted successfully.\n")
                )
                self.stdout.write(
                    "The bot can now be updated via long polling "
                    "with /python manage.py telegram_poll\n"
                )
            else:
                self.stderr.write(
                    f"✗ Failed to delete webhook: {result}\n"
                )
        except Exception as e:
            self.stderr.write(f"✗ Failed to delete webhook: {e}\n")