from django.core.management.base import BaseCommand

from expenses.utils.tools import change_account_from_assoc


class Command(BaseCommand):
    help = "Re-assign transactions in active periods to the account of the association whose token they contain"

    def handle(self, *args, **options):
        self.stdout.write(f"Re-assigned {len(change_account_from_assoc())} transactions")
