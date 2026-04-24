"""Populate predefined transfer errors."""

from django.core.management.base import BaseCommand

from transfers.error_codes import ERRORS
from transfers.models import Error


class Command(BaseCommand):
    """Insert multilingual error codes without duplication."""

    help = "Populate predefined transfer error codes."

    def handle(self, *args, **options):
        created = 0
        for code, en, ru, uz in ERRORS:
            _, was_created = Error.objects.get_or_create(
                code=code,
                defaults={"en": en, "ru": ru, "uz": uz},
            )
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"Populate complete. Created {created} records."))
