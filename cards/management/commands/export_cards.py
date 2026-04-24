"""Management command for exporting cards to CSV."""

from pathlib import Path

from django.core.management.base import BaseCommand

from cards.services import export_cards_to_csv


class Command(BaseCommand):
    """Export cards with optional filters."""

    help = "Export cards to CSV using optional filters."

    def add_arguments(self, parser):
        parser.add_argument("--status", default="")
        parser.add_argument("--card-number", default="")
        parser.add_argument("--phone", default="")
        parser.add_argument("--output", default="artifacts/cards_export.csv")

    def handle(self, *args, **options):
        csv_text = export_cards_to_csv(
            status=options["status"],
            card_number=options["card_number"],
            phone=options["phone"],
        )
        output = Path(options["output"])
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(csv_text, encoding="utf-8", newline="")
        self.stdout.write(self.style.SUCCESS(f"Cards exported to {output}"))
