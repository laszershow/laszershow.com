"""Management command to manually rotate daily puzzle letter values."""
from django.core.management.base import BaseCommand, CommandError
from django.db.models import F

from arcade.cipher_score import get_puzzle_date
from arcade.models import ArcadeGame

DEFAULT_DAILY_SLUGS = ("cipher-shift", "cipher-score")


class Command(BaseCommand):
    help = "Bump daily_seed_revision to immediately generate fresh letter values for daily cipher games."

    def add_arguments(self, parser):
        parser.add_argument(
            "slugs",
            nargs="*",
            help="Game slug(s) to refresh (default: cipher-shift cipher-score).",
        )

    def handle(self, *args, **options):
        slugs = options["slugs"] or list(DEFAULT_DAILY_SLUGS)
        qs = ArcadeGame.objects.filter(slug__in=slugs)
        found = set(qs.values_list("slug", flat=True))
        missing = [s for s in slugs if s not in found]
        if missing:
            raise CommandError(f"Unknown arcade game slug(s): {', '.join(missing)}")

        qs.update(daily_seed_revision=F("daily_seed_revision") + 1)
        today = get_puzzle_date().isoformat()
        for game in ArcadeGame.objects.filter(slug__in=slugs).order_by("slug"):
            self.stdout.write(
                self.style.SUCCESS(
                    f"Refreshed {game.slug} for {today} -> daily_seed_revision={game.daily_seed_revision}"
                )
            )
