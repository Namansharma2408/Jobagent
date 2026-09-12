"""Management command to configure the Telegram webhook.

Usage:
    python manage.py configure_telegram_webhook \
        --url https://example.com/api/webhooks/telegram/

Validates configuration, constructs the public webhook URL,
sets the webhook, sets the secret token, and prints result.
"""

from django.core.management.base import BaseCommand
from django.conf import settings
import os

from apps.notifications.telegram_client import (
    telegram_configured,
    validate_telegram_config,
    set_webhook,
    delete_webhook,
    get_webhook_info,
    get_bot_info,
)


class Command(BaseCommand):
    help = "Configure the Telegram webhook URL and settings"

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            type=str,
            help="Public HTTPS URL for the webhook endpoint (e.g., https://example.com/api/webhooks/telegram/)",
        )
        parser.add_argument(
            "--secret-token",
            type=str,
            default=None,
            help="Secret token for webhook validation (generated automatically if not provided)",
        )

    def handle(self, *args, **options):
        url = options.get("url")
        secret_token = options.get("secret_token")

        if not url:
            self.stderr.write(
                "Error: --url is required.\n"
            )
            self.stderr.write(
                "Example: python manage.py configure_telegram_webhook "
                "--url https://example.com/api/webhooks/telegram/\n"
            )
            return

        # Validate configuration
        if not telegram_configured():
            self.stderr.write(
                "Telegram not fully configured. Set TELEGRAM_BOT_TOKEN and "
                "TELEGRAM_WEBHOOK_SECRET.\n"
            )
            return

        try:
            validate_telegram_config()
        except ValueError as e:
            self.stderr.write(f"Configuration error: {e}\n")
            return

        # If no secret token provided, generate one
        if not secret_token:
            import secrets
            secret_token = secrets.token_urlsafe(32)
            self.stdout.write(
                f"Generated webhook secret token: {secret_token}\n"
            )
            self.stdout.write(
                "⚠️  Save this secret token - you will need it as "
                "TELEGRAM_WEBHOOK_SECRET and in the X-"
                "Telegram-Bot-Api-Secret-Token header.\n"
            )

        # Set the webhook
        self.stdout.write(f"Setting webhook URL: {url}\n")
        try:
            result = set_webhook(url=url, secret_token=secret_token)
            self.stdout.write(
                self.style.SUCCESS("✓ Webhook set successfully.\n")
            )
        except Exception as e:
            self.stderr.write(f"✗ Failed to set webhook: {e}\n")
            return

        # Set the allowed updates (optional but recommended)
        try:
            token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
            base_url = f"https://api.telegram.org/bot{token}/setUpdates"
            import requests

            # Set allowed update types to only receive messages
            updates_response = requests.post(
                base_url + "/setWebhook",
                json={"allowed_updates": ["message"]},
                timeout=10,
            )
            if updates_response.status_code == 200:
                updates_data = updates_response.json()
                if updates_data.get("ok"):
                    self.stdout.write(
                        "✓ Allowed updates set to 'message' only.\n"
                    )
                else:
                    self.stdout.write(
                        f"⚠️  Allowed updates update: {updates_data}\n"
                    )
        except Exception:
            # This is not critical; just log it
            pass

        # Get webhook info to verify
        try:
            info = get_webhook_info()
            self.stdout.write("\nWebhook information:\n")
            self.stdout.write(f"  URL: {info.get('url', 'not set')}\n")
            self.stdout.write(
                f"  Pending update count: {info.get('pending_update_count', 0)}\n"
            )
            self.stdout.write(
                f"  Last error date: {info.get('last_error_date', 'none')}\n"
            )
            if info.get("last_error_message"):
                self.stdout.write(
                    f"  Last error message: {info.get('last_error_message')}\n"
                )
        except Exception as e:
            self.stdout.write(
                f"\nCould not retrieve webhook info: {e}\n"
            )

        self.stdout.write("\n✅ Webhook configuration complete.\n")
        self.stdout.write(
            "Configure your ngrok/cloudflare tunnel to expose "
            "your local Django dev server, then point your "
            "Telegram bot to:\n"
            f"  {url}\n"
        )