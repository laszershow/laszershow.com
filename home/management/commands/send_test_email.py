"""Management command to verify outbound transactional SMTP email configuration."""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send a test email to verify SMTP configuration (uses console backend when EMAIL_HOST is unset)."

    def add_arguments(self, parser):
        parser.add_argument("recipient", help="Destination email address for the test message.")

    def handle(self, *args, **options):
        recipient = options["recipient"].strip()
        if "@" not in recipient or "." not in recipient.split("@", 1)[-1]:
            raise CommandError(f"Invalid email address: {recipient}")

        sent = send_mail(
            subject="laszershow.com — transactional email test",
            message=(
                "This is a test email from laszershow.com confirming that outbound "
                f"email delivery ({settings.EMAIL_BACKEND}) is working."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Sent {sent} test email to {recipient} via {settings.EMAIL_BACKEND}"
            )
        )
