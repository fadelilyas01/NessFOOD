"""
Management command to purge honeypot intrusion logs older than 30 days (Loi 25 / RGPD).
"""

from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.core.models import HoneypotEvent


class Command(BaseCommand):
    help = 'Deletes HoneypotEvent records older than 30 days for Loi 25 / RGPD compliance.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Retention window in days (maximum 30 days enforced).',
        )

    def handle(self, *args, **options):
        days = min(max(options['days'], 1), 30)
        cutoff = timezone.now() - timedelta(days=days)
        deleted_count, _ = HoneypotEvent.objects.filter(created_at__lt=cutoff).delete()
        self.stdout.write(
            self.style.SUCCESS(
                f'Purged {deleted_count} HoneypotEvent record(s) older than {days} days.'
            )
        )
