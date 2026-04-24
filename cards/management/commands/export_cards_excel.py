"""Export cards to Excel for spreadsheet analysis."""

from pathlib import Path

from django.core.management.base import BaseCommand
from openpyxl import Workbook

from cards.models import Card
from cards.utils import format_card_number


class Command(BaseCommand):
    """Write the cards table to an Excel workbook."""

    help = "Export the cards table to Excel."

    def add_arguments(self, parser):
        parser.add_argument("--output", default="artifacts/cards_table.xlsx")

    def handle(self, *args, **options):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "cards"
        sheet.append(["card_number", "expire", "phone", "status", "balance"])
        for card in Card.objects.all():
            sheet.append(
                [
                    format_card_number(card.card_number),
                    card.expire,
                    card.phone,
                    card.status,
                    f"{card.balance:.2f}",
                ]
            )
        output = Path(options["output"])
        output.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output)
        self.stdout.write(self.style.SUCCESS(f"Cards Excel exported to {output}"))
