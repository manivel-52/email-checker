from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from lists.models import EmailList


class Command(BaseCommand):
    help = "Delete email lists (and their results) older than 30 days."

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=30)
        old_lists = EmailList.objects.filter(created_at__lt=cutoff)
        deleted_count, _ = old_lists.delete()
        self.stdout.write(f"Deleted {deleted_count} record(s) older than 30 days.")
