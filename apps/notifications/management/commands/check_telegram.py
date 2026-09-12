"""Management command to check Telegram configuration status.

Usage:
    python manage.py check_telegram

Reports:
- Whether Telegram credentials are configured
- Bot token and username status
- Webhook secret validation
- Allowed user ID configuration
- Overall readiness status
"""

from django.core.management.base import BaseCommand
from django.conf import settings
import os

from apps.notifications.telegram_client import (
    telegram_configured,
    validate_telegram_config,
    get_bot_info,
    normalize_telegram_identifier,
)


class Command(BaseCommand):
    help = "Check Telegram configuration status for JobAgent"

    def handle(self, *args, **options):
        self.stdout.write("Telegram configuration check\n")
        self.stdout.write("=" * 50 + "\n")

        # Check if configured
        configured = telegram_configured()
        self.stdout.write(
            f"Telegram configured: {'YES' if configured else 'NO'}\n"
        )

        if configured:
            self.stdout.write("✓ All required environment variables are set\n")

            try:
                validate_telegram_config()
                self.stdout.write("✓ Configuration validation passed\n")
            except ValueError as e:
                self.stdout.write(
                    f"✗ Configuration error: {e}\n"
                )
        else:
            missing = []
            for name in [
                "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_WEBHOOK_SECRET",
            ]:
                val = os.environ.get(name)
                if not val:
                    missing.append(name)
                else:
                    self.stdout.write(
                        f"  {name}: ****** (set)\n"
                    )

            if missing:
                self.stdout.write(
                    f"✗ Missing: {', '.join(missing)}\n"
                )

            # Show what IS set
            for name in [
                "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_WEBHOOK_SECRET",
            ]:
                val = os.environ.get(name)
                if val:
                    self.stdout.write(
                        f"  {name}: ****** (set)\n"
                    )

        # Check bot info if token is configured
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if token:
            try:
                info = get_bot_info()
                self.stdout.write(
                    f"\nBot info:\n"
                )
                self.stdout.write(f"  ID: {info.get('id')}\n")
                self.stdout.write(f"  Username: {info.get('username')}\n")
                self.stdout.write(f"  Name: {info.get('first_name')}\n")
            except Exception as e:
                self.stdout.write(
                    f"\nBot info: Could not retrieve - {e}\n"
                )

        # Check allowed user ID
        allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID")
        if allowed_user_id:
            self.stdout.write(
                f"\nAllowed user ID: {allowed_user_id} (set)\n"
            )
        else:
            self.stdout.write(
                f"\nAllowed user ID: (not set - all users may interact)\n"
            )

        # Webhook secret
        webhook_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
        if webhook_secret:
            self.stdout.write(
                f"Webhook secret: ****** (set)\n"
            )
        else:
            self.stdout.write(
                f"Webhook secret: (not set)\n"
            )

        # Final status
        if configured:
            self.stdout.write(
                self.style.SUCCESS("\nStatus: READY\n")
            )
        else:
            self.stdout.write(
                self.style.WARNING("\nStatus: CONFIGURATION NEEDED\n")
            )