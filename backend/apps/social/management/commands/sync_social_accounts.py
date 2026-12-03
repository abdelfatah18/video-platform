from django.core.management.base import BaseCommand

from apps.social.services import sync_all_accounts


class Command(BaseCommand):
    help = "Synchronise videos from every connected social account (run from cron/Celery beat)."

    def handle(self, *args, **options):
        summary = sync_all_accounts()
        if not summary:
            self.stdout.write("No connected accounts to sync.")
        for account_id, outcome in summary.items():
            self.stdout.write(f"account {account_id}: {outcome}")
