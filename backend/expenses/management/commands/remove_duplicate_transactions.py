from django.core.management.base import BaseCommand
from django.db.models import Count, Min

from expenses.models import Transaction


class Command(BaseCommand):
    help = "Find duplicate transactions and delete all but the oldest one"
    destructive = True

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be deleted without actually deleting",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        groups = (
            # Group by identifier: identical rows from the same file carry #2, #3... and are not duplicates
            Transaction.objects.exclude(identifier__isnull=True)
            .exclude(identifier="")
            .values("identifier")
            .annotate(count=Count("id"), keep_id=Min("id"))
            .filter(count__gt=1)
        )

        if not groups.exists():
            self.stdout.write("No duplicate transactions found.")
            return

        total_deleted = 0

        for group in groups:
            duplicates = Transaction.objects.filter(identifier=group["identifier"]).exclude(id=group["keep_id"])

            count = duplicates.count()
            self.stdout.write(f"{'[DRY RUN] ' if dry_run else ''}Removing {count} duplicate(s): {group['identifier']}")

            if not dry_run:
                duplicates.delete()

            total_deleted += count

        action = "Would remove" if dry_run else "Removed"
        self.stdout.write(f"{action} {total_deleted} duplicate transaction(s).")
