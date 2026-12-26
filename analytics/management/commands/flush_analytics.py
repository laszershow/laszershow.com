"""Management command to flush buffered pageview and visitor analytics to PostgreSQL."""
from django.core.management.base import BaseCommand

from analytics.buffer import flush_pageview_buffer


class Command(BaseCommand):
    help = "Flush cached pageview counters and DAU/MAU/YAU visitor hashes to PostgreSQL."

    def handle(self, *args, **options):
        stats = flush_pageview_buffer()
        self.stdout.write(
            self.style.SUCCESS(
                f"Flushed {stats['pageviews']} pageview(s) and {stats['visitors']} visitor bucket(s)."
            )
        )
