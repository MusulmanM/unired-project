from __future__ import annotations

import csv
import io
from dataclasses import dataclass

from openpyxl import load_workbook

from .models import Card
from .utils import (
    card_fingerprint,
    encrypt_card_number,
    format_card_number,
    format_phone,
    is_expired,
    normalize_card_number,
    normalize_expiry,
    normalize_phone,
    parse_balance,
    prepare_message,
    send_message,
)


@dataclass
class ImportResult:
    imported: int
    errors: list[str]


def import_cards_from_excel(file_obj) -> ImportResult:
    workbook = load_workbook(file_obj)
    sheet = workbook.active
    headers = [str(cell.value).strip().lower() for cell in sheet[1]]
    expected = ["card_number", "expire", "phone", "status", "balance"]
    expected_with_owner = ["card_number", "expire", "phone", "status", "balance", "owner_name"]
    if headers != expected and headers != expected_with_owner:
        raise ValueError(f"Invalid headers. Expected {expected} or {expected_with_owner}.")
    imported = 0
    errors: list[str] = []
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        row_values = list(row)
        raw_card, raw_expire, raw_phone, raw_status, raw_balance = row_values[:5]
        raw_owner_name = row_values[5] if len(row_values) > 5 else ""
        try:
            normalized_card = normalize_card_number(str(raw_card))
            normalized_expire = normalize_expiry(str(raw_expire))
            normalized_phone = normalize_phone(str(raw_phone or ""))
            formatted_phone = format_phone(normalized_phone) if normalized_phone else ""
            status = str(raw_status).strip().lower()
            if is_expired(normalized_expire):
                status = "expired"
            if status not in {"active", "inactive", "expired"}:
                raise ValueError("Status is invalid.")
            balance = parse_balance(raw_balance)
            Card.objects.update_or_create(
                card_number_hash=card_fingerprint(normalized_card),
                defaults={
                    "encrypted_card_number": encrypt_card_number(normalized_card),
                    "last4": normalized_card[-4:],
                    "owner_name": str(raw_owner_name or "").strip(),
                    "expire": normalized_expire,
                    "phone": formatted_phone,
                    "status": status,
                    "balance": balance,
                },
            )
            imported += 1
        except Exception as exc:
            errors.append(f"Row {row_number}: {exc}")
    return ImportResult(imported=imported, errors=errors)


def export_cards_to_csv(*, status: str = "", card_number: str = "", phone: str = "") -> str:
    queryset = Card.objects.all()
    if status:
        queryset = queryset.filter(status=status)
    if card_number:
        queryset = queryset.filter(card_number_hash=card_fingerprint(card_number))
    if phone:
        queryset = queryset.filter(phone=format_phone(phone))

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["card_number", "expire", "phone", "status", "balance"])
    for card in queryset:
        writer.writerow(
            [
                format_card_number(card.card_number),
                card.expire,
                card.phone,
                card.status,
                f"{card.balance:.2f}",
            ]
        )
    return buffer.getvalue()


def send_messages_for_cards(*, status: str) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for card in Card.objects.filter(status=status):
        message = prepare_message(card.card_number, card.balance)
        results.append(send_message(message))
    return results
