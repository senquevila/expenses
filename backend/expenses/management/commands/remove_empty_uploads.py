from django.core.management.base import BaseCommand
from django.db.models import Count

from expenses.models import Upload


class Command(BaseCommand):
    help = "Delete uploads that have no transactions"
    destructive = True

    def handle(self, *args, **options):
        deleted, _ = Upload.objects.annotate(n=Count("transaction")).filter(n=0).delete()
        self.stdout.write(f"Removed {deleted} uploads")
