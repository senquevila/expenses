from django.core.management.base import BaseCommand

from expenses.utils.tools import remove_invalid_transactions


class Command(BaseCommand):
    help = "Delete every transaction in the invalid account"
    destructive = True

    def handle(self, *args, **options):
        self.stdout.write(f"Removed {remove_invalid_transactions()} invalid transactions")
