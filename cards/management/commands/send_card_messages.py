"""Management command that simulates card notifications."""

from django.core.management.base import BaseCommand

from cards.services import send_messages_for_cards


class Command(BaseCommand):
    """Send fake messages to cards filtered by status."""

    help = "Send simulated Telegram messages to cards by status."

    def add_arguments(self, parser):
        parser.add_argument("--status", required=True)

    def handle(self, *args, **options):
        results = send_messages_for_cards(status=options["status"])
        self.stdout.write(self.style.SUCCESS(f"Sent {len(results)} messages."))
