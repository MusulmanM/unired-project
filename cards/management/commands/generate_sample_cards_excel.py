"""Generate the sample Excel file required by the task."""

from pathlib import Path

from django.core.management.base import BaseCommand
from openpyxl import Workbook


SAMPLE_ROWS = [
    ["8600 4835 2559 2899", "2025-07", "973-03-03", "expired", "200.00"],
    ["8600855254356990", "03.2026", "", "active", "842,714,800.00"],
    ["8600327218840361", "2026-08", "99 973 03 03", "active", "22,300.00"],
    ["8600 3901 0981 2774", "04/25", "", "active", "8,911,200.00"],
    ["8600 0871 2045 1520", "11.2026", "973-03-03", "expired", "400.00"],
    ["8600910092834567", "07/26", "", "expired", "684,214,300.00"],
    ["8600 1234 5678 9012", "12/24", "99 973 03 03", "inactive", "5,000.00"],
    ["8600 7843 9910 1122", "06.2024", "", "inactive", "0.00"],
]


class Command(BaseCommand):
    """Create an Excel workbook with sample card rows."""

    help = "Generate sample cards.xlsx."

    def add_arguments(self, parser):
        parser.add_argument("--output", default="artifacts/cards_sample.xlsx")

    def handle(self, *args, **options):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "cards"
        sheet.append(["card_number", "expire", "phone", "status", "balance"])
        for row in SAMPLE_ROWS:
            sheet.append(row)
        output = Path(options["output"])
        output.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output)
        self.stdout.write(self.style.SUCCESS(f"Sample Excel saved to {output}"))
