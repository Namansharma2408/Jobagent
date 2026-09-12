"""Management command to send a test WhatsApp message.

Usage:
    python manage.py send_test_whatsapp

Sends a test message to the JOBAGENT_WHATSAPP_TO number
and prints the Twilio Message SID.
"""

from django.core.management.base import BaseCommand
from apps.notifications.twilio_client import send_whatsapp_message, twilio_configured


class Command(BaseCommand):
    help = "Send a test WhatsApp message through Twilio"

    def handle(self, *args, **options):
        if not twilio_configured():
            self.stderr.write(
                "Twilio not configured. Set TWILIO_ACCOUNT_SID, "
                "TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM, and "
                "JOBAGENT_WHATSAPP_TO environment variables.\n"
            )
            return

        test_body = (
            "🤖 JobAgent Test Message\n\n"
            "This is a test message from your JobAgent system.\n"
            "No action required. This message confirms the Twilio "
            "integration is working correctly.\n\n"
            "— JobAgent"
        )

        self.stdout.write("Sending test WhatsApp message...\n")

        try:
            sid = send_whatsapp_message(
                to=os.environ["JOBAGENT_WHATSAPP_TO"],
                body=test_body,
            )
            self.stdout.write(
                self.style.SUCCESS(f"✓ Message sent successfully.\n")
            )
            self.stdout.write(f"Message SID: {sid}\n")
        except Exception as e:
            self.stderr.write(
                f"✗ Failed to send message: {e}\n"
            )