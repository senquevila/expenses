from django.core.management.base import BaseCommand
from django.db.models import Sum

from expenses.models import Period, Transaction


class Command(BaseCommand):
    help = "Recalculate the period total"

    def handle(self, *args, **options):
        for expense in Transaction.objects.valid().values("period").annotate(total=Sum("local_amount")):
            period = Period.objects.get(pk=expense["period"])
            period.total = expense["total"]
            period.save()
            self.stdout.write(f"Updated period {period} with {expense['total']}")
