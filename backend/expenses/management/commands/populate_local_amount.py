from django.core.management.base import BaseCommand

from expenses.models import Transaction


class Command(BaseCommand):
    help = "Populate the expenses' local amounts"

    def handle(self, *args, **options):
        updated = 0
        for expense in Transaction.objects.exclude(local_amount=0, currency__alpha3="HND"):
            expense.local_amount = expense.get_local_amount
            expense.save()
            updated += 1
        self.stdout.write(f"Updated {updated} transactions")
