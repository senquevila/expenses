from django.core.management.base import BaseCommand

from expenses.models import AccountUsage


class Command(BaseCommand):
    help = "Refresh the account usage ranking used to sort accounts in the transaction form"

    def handle(self, *args, **options):
        AccountUsage.refresh()
        self.stdout.write("Account usage refreshed")
