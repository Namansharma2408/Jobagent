"""Management command to check Twilio configuration status.

Usage:
    python manage.py check_twilio

Reports:
- Whether Twilio credentials are configured
- WhatsApp sender/receiver numbers
- Signature validation status
- Overall readiness status
"""

from django.core.management.base import BaseCommand
from django.conf import settings
import os

from apps.notifications.twilio_client import twilio_configured, validate_twilio_config


class Command(BaseCommand):
    help = "Check Twilio configuration status for JobAgent"

    def handle(self, *args, **options):
        self.stdout.write("Twilio configuration check\n")
        self.stdout.write("=" * 50 + "\n")

        # Check if configured
        configured = twilio_configured()
        self.stdout.write(
            f"Twilio configured: {'YES' if configured else 'NO'}\n"
        )

        if configured:
            self.stdout.write("✓ All required environment variables are set\n")

            try:
                validate_twilio_config()
                self.stdout.write("✓ Configuration validation passed\n")
            except ValueError as e:
                self.stdout.write(
                    f"✗ Configuration error: {e}\n"
                )
        else:
            missing = []
            for name in [
                "TWILIO_ACCOUNT_SID",
                "TWILIO_AUTH_TOKEN",
                "TWILIO_WHATSAPP_FROM",
                "JOBAGENT_WHATSAPP_TO",
            ]:
                val = os.environ.get(name)
                if not val:
                    missing.append(name)
                else:
                    # Mask most values, only show label
                    if "TOKEN" in name or "TOKEN" in name.upper():
                        self.stdout.write(
                            f"  {name}: ****** (set)\n"
                        )
                    else:
                        self.stdout.write(
                            f"  {name}: {val}\n"
                        )

            if missing:
                self.stdout.write(
                    f"✗ Missing: {', '.join(missing)}\n"
                )

            # Show what IS set
            for name in [
                "TWILIO_ACCOUNT_SID",
                "TWILIO_AUTH_TOKEN",
                "TWILIO_WHATSAPP_FROM",
                "JOBAGENT_WHATSAPP_TO",
            ]:
                val = os.environ.get(name)
                if val:
                    if "TOKEN" in name.upper():
                        self.stdout.write(
                            f"  {name}: ****** (set)\n"
                        )
                    else:
                        self.stdout.write(
                            f"  {name}: {val}\n"
                        )

        # Check signature validation
        validate_flag = os.environ.get("TWILIO_VALIDATE_SIGNATURE", "true")
        self.stdout.write(
            f"Signature validation: {validate_flag} (default: true)\n"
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