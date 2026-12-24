from django.core.management.base import BaseCommand, CommandError

from expenses.utils.tools import create_dollar_conversion


class Command(BaseCommand):
    help = "Fetch today's USD exchange rate from SCRAPING_URL (skipped if it already exists)"

    def handle(self, *args, **options):
        data, status = create_dollar_conversion()
        if status >= 400:
            raise CommandError(data["message"])
        self.stdout.write(data["message"])
