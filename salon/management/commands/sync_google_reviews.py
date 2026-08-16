from django.core.management.base import BaseCommand, CommandError

from salon.services.google_reviews import fetch_google_reviews


class Command(BaseCommand):
    help = "Fetch latest Google reviews for Blue dreams curly hair salon"

    def add_arguments(self, parser):
        parser.add_argument(
            "--max",
            dest="max_reviews",
            default=6,
            type=int,
            help="Maximum number of latest reviews to sync",
        )

    def handle(self, *args, **options):
        max_reviews = options["max_reviews"]
        try:
            result = fetch_google_reviews(max_reviews=max_reviews)
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Fetched {len(result['reviews'])} review(s) for place {result['place_id']}"
            )
        )
