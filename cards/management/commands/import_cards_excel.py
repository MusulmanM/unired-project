"""Import cards from an Excel file via management command."""

from django.core.management.base import BaseCommand, CommandError

from cards.services import import_cards_from_excel


class Command(BaseCommand):
    """Import cards outside the admin interface for automation."""

    help = "Import cards from an Excel file."

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **options):
        try:
            with open(options["path"], "rb") as file_obj:
                result = import_cards_from_excel(file_obj)
        except FileNotFoundError as exc:
            raise CommandError(f"File not found: {options['path']}") from exc
        self.stdout.write(self.style.SUCCESS(f"Imported {result.imported} rows."))
        for error in result.errors:
            self.stdout.write(self.style.WARNING(error))
