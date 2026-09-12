"""Management command to check Telegram webhook status.

Usage:
    python manage.py telegram_webhook_status

Calls Telegram's getWebhookInfo API and displays:
- Webhook URL
- Pending update count
- Last error information
"""

from django.core.management.base import BaseCommand
from apps.notifications.telegram_client import get_webhook_info, telegram_configured


class Command(BaseCommand):
    help = "Check Telegram webhook status and health"

    def handle(self, *args, **options):
        if not telegram_configured():
            self.stderr.write(
                "Telegram not configured. Set TELEGRAM_BOT_TOKEN and "
                "TELEGRAM_WEBHOOK_SECRET.\n"
            )
            return

        try:
            info = get_webhook_info()
            self.stdout.write("Telegram webhook status\n")
            self.stdout.write("=" * 40 + "\n")
            self.stdout.write(f"URL: {info.get('url', 'not set')}\n")
            self.stdout.write(
                f"Pending update count: {info.get('pending_update_count', 0)}\n"
            )
            self.stdout.write(
                f"Last error date: {info.get('last_error_date', 'none')}\n"
            )
            if info.get("last_error_message"):
                self.stdout.write(
                    f"Last error message: {info.get('last_error_message')}\n"
                )
            else:
                self.stdout.write("Last error message: (none)\n")

            # Health check
            pending = info.get("pending_update_count", 0)
            if pending == 0:
                self.stdout.write(
                    self.style.SUCCESS("\nWebhook healthy: no pending updates.\n")
                )
            else:
                self.stdout.write(
                    f"\n⚠️  {pending} pending update(s) detected.\n"
                )

        except Exception as e:
            self.stderr.write(f"✗ Failed to get webhook info: {e}\n")