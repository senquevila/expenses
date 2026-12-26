from collections import Counter

from django.core.management.base import BaseCommand

from expenses.models import Transaction
from expenses.utils.identifier import make_transaction_identifier


class Command(BaseCommand):
    help = "Recalculate transaction identifiers to a uniform canonical hash"

    def handle(self, *args, **options):
        transactions = Transaction.objects.select_related("currency").order_by("id")
        total = transactions.count()
        updated = 0
        skipped = 0
        seen = Counter()

        for tx in transactions:
            if not tx.payment_date or not tx.amount or not tx.currency:
                skipped += 1
                continue

            # ponytail: identical rows get #2, #3... in id order, even across uploads
            key = (tx.payment_date, tx.description, f"{abs(tx.amount):.2f}", tx.currency.alpha3)
            seen[key] += 1
            new_identifier = make_transaction_identifier(*key, occurrence=seen[key])

            if tx.identifier != new_identifier:
                tx.identifier = new_identifier
                tx.save(update_fields=["identifier"])
                updated += 1

        self.stdout.write(f"Total: {total} | Updated: {updated} | Skipped: {skipped}")
