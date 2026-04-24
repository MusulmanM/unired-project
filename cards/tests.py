"""Tests for card processing flows."""

from __future__ import annotations

from io import BytesIO

from django.core.management import call_command
from django.test import TestCase
from openpyxl import Workbook

from cards.models import Card
from cards.services import export_cards_to_csv, import_cards_from_excel
from cards.utils import (
    card_fingerprint,
    encrypt_card_number,
    format_phone,
    normalize_expiry,
)


class CardImportTests(TestCase):

    def build_workbook(self) -> BytesIO:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["card_number", "expire", "phone", "status", "balance"])
        sheet.append(["8600 1234 5678 9012", "2028-07", "99 973 03 03", "active", "12000.25"])
        sheet.append(["invalid", "2028-01", "", "active", "1"])
        file_obj = BytesIO()
        workbook.save(file_obj)
        file_obj.seek(0)
        return file_obj


    def test_import_cards_from_excel_tracks_errors(self):
        result = import_cards_from_excel(self.build_workbook())
        self.assertEqual(result.imported, 1)
        self.assertEqual(len(result.errors), 1)
        card = Card.objects.get()
        self.assertEqual(card.phone, format_phone("+998999730303"))
        self.assertEqual(card.expire, normalize_expiry("2028-07"))


    def test_export_cards_to_csv_filters_by_card_number(self):
        Card.objects.create(
            encrypted_card_number=encrypt_card_number("8600123456789012"),
            last4="9012",
            card_number_hash=card_fingerprint("8600123456789012"),
            expire="07/28",
            phone="+998 99 973 03 03",
            status="active",
            balance="10.00",
        )
        csv_text = export_cards_to_csv(card_number="8600123456789012")
        self.assertIn("8600 1234 5678 9012", csv_text)


    def test_sample_excel_command_generates_file(self):
        call_command("generate_sample_cards_excel", output="artifacts/test_cards_sample.xlsx")
