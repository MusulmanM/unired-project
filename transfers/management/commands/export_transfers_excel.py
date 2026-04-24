"""Export transfers to Excel."""

from pathlib import Path

from django.core.management.base import BaseCommand
from openpyxl import Workbook

from transfers.models import Transfer


class Command(BaseCommand):
    """Write transfer records to an Excel workbook."""

    help = "Export the transfers table to Excel."

    def add_arguments(self, parser):
        parser.add_argument("--output", default="artifacts/transfers_table.xlsx")

    def handle(self, *args, **options):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "transfers"
        sheet.append(
            [
                "ext_id",
                "sender_phone",
                "receiver_phone",
                "sending_amount",
                "currency",
                "receiving_amount",
                "state",
                "created_at",
            ]
        )
        for transfer in Transfer.objects.all():
            sheet.append(
                [
                    transfer.ext_id,
                    transfer.sender_phone,
                    transfer.receiver_phone,
                    f"{transfer.sending_amount:.2f}",
                    transfer.currency,
                    f"{transfer.receiving_amount:.2f}",
                    transfer.state,
                    transfer.created_at.isoformat(),
                ]
            )
        output = Path(options["output"])
        output.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output)
        self.stdout.write(self.style.SUCCESS(f"Transfers Excel exported to {output}"))
