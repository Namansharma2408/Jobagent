"""Management command to send a test Telegram message.

Usage:
    python manage.py send_test_telegram

Sends a test message to the configured Telegram chat/user
and prints the Telegram message_id.

Example:
    python manage.py send_test_telegram
"""

from django.core.management.base import BaseCommand
from apps.notifications.telegram_client import (
    telegram_configured,
    send_telegram_message,
    get_bot_info,
    normalize_telegram_identifier,
)
import os


class Command(BaseCommand):
    help = "Send a test Telegram message through the Bot API"

    def handle(self, *args, **options):
        if not telegram_configured():
            self.stderr.write(
                "Telegram not configured. Set TELEGRAM_BOT_TOKEN and "
                "TELEGRAM_WEBHOOK_SECRET environment variables.\n"
            )
            return

        # Try to get the bot info to verify the token works
        try:
            info = get_bot_info()
            self.stdout.write(
                f"Bot connected: @{info.get('username', 'unknown')}\n"
            )
        except Exception as e:
            self.stderr.write(
                f"✗ Failed to verify bot token: {e}\n"
            )
            return

        test_body = (
            "🤖 JobAgent Test Message\n\n"
            "This is a test message from your JobAgent system.\n"
            "No action required. This message confirms the Telegram "
            "integration is working correctly.\n\n"
            "— JobAgent"
        )

        # Determine the chat_id - try TELEGRAM_ALLOWED_USER_ID first
        chat_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID")
        if not chat_id:
            self.stderr.write(
                "TELEGRAM_ALLOWED_USER_ID not set; cannot determine target chat.\n"
            )
            return

        self.stdout.write("Sending test Telegram message...\n")

        try:
            result = send_telegram_message(
                chat_id=chat_id,
                body=test_body,
            )
            self.stdout.write(
                self.style.SUCCESS(f"✓ Message sent successfully.\n")
            )
            self.stdout.write(f"Message ID: {result.get('message_id')}\n")
            self.stdout.write(f"Chat ID: {result.get('chat', {}).get('id')}\n")
        except Exception as e:
            self.stderr.write(
                f"✗ Failed to send message: {e}\n"
            )