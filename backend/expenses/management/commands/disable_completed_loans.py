from django.core.management.base import BaseCommand
from django.utils import timezone

from expenses.models import Loan


class Command(BaseCommand):
    help = "Deactivate loans whose end date has passed"

    def handle(self, *args, **options):
        today = timezone.now().date()
        # end_date is a computed property, so filter in Python
        completed = [loan.pk for loan in Loan.objects.filter(is_active=True) if loan.end_date < today]
        updated = Loan.objects.filter(pk__in=completed).update(is_active=False)
        self.stdout.write(f"Disabled {updated} completed loans")
