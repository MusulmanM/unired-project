from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime
from decimal import Decimal

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

from TG_bot.services import notify_admins

logger = logging.getLogger("cards")


def _cipher() -> Fernet:
    key = settings.CARD_ENCRYPTION_KEY
    if not key:
        raise ValueError("CARD_ENCRYPTION_KEY is not configured.")
    return Fernet(key.encode())


def normalize_card_number(raw_card: str) -> str:
    digits = re.sub(r"\D", "", raw_card or "")
    if len(digits) != 16:
        raise ValueError("Card number must contain exactly 16 digits.")
    return digits


def format_card_number(raw_card: str) -> str:
    card_number = normalize_card_number(raw_card)
    return " ".join(card_number[index : index + 4] for index in range(0, 16, 4))


def normalize_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if not digits:
        return ""
    if len(digits) == 7:
        digits = f"99899{digits}"
    elif len(digits) == 9:
        digits = f"998{digits}"
    elif len(digits) == 12 and digits.startswith("998"):
        pass
    else:
        raise ValueError("Phone number is invalid.")
    return f"+{digits}"


def format_phone(raw_phone: str) -> str:
    normalized = normalize_phone(raw_phone)
    if not normalized:
        return ""
    digits = normalized[1:]
    return f"+{digits[:3]} {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"


def normalize_expiry(raw_expiry: str) -> str:
    value = (raw_expiry or "").strip()
    if not value:
        raise ValueError("Expiry value is required.")
    cleaned = re.sub(r"[.\-]", "/", value)
    if re.fullmatch(r"\d{2}/\d{2}", cleaned):
        month, year = cleaned.split("/")
        year = f"20{year}"
    elif re.fullmatch(r"\d{2}/\d{4}", cleaned):
        month, year = cleaned.split("/")
    elif re.fullmatch(r"\d{4}/\d{2}", cleaned):
        year, month = cleaned.split("/")
    else:
        raise ValueError("Expiry format is invalid.")
    month_value = int(month)
    if not 1 <= month_value <= 12:
        raise ValueError("Expiry month must be between 1 and 12.")
    return f"{month_value:02d}/{str(year)[-2:]}"


def is_expired(expiry: str, now: datetime | None = None) -> bool:
    current = now or datetime.now()
    month, year = expiry.split("/")
    expiry_date = datetime(year=2000 + int(year), month=int(month), day=1)
    current_month = datetime(year=current.year, month=current.month, day=1)
    return expiry_date < current_month


def parse_balance(raw_balance: object) -> Decimal:
    if raw_balance in (None, ""):
        return Decimal("0.00")
    cleaned = str(raw_balance).replace(",", "").strip()
    return Decimal(cleaned)


def card_fingerprint(card_number: str) -> str:
    return hashlib.sha256(normalize_card_number(card_number).encode()).hexdigest()


def encrypt_card_number(card_number: str) -> str:
    return _cipher().encrypt(normalize_card_number(card_number).encode()).decode()


def decrypt_card_number(cipher_text: str) -> str:
    try:
        return _cipher().decrypt(cipher_text.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Stored card data cannot be decrypted.") from exc


def mask_card_number(card_number: str) -> str:
    normalized = normalize_card_number(card_number)
    return f"{normalized[:6]}******{normalized[-4:]}"


def mask_phone(phone: str) -> str:
    normalized = normalize_phone(phone)
    if not normalized:
        return ""
    return f"{normalized[:7]}***{normalized[-2:]}"


def prepare_message(card_number: str, balance: Decimal, lang: str = "UZ") -> str:
    templates = {
        "UZ": "Sizning kartangiz {card} aktiv va foydalanishga {balance} UZS mavjud!",
        "EN": "Your card {card} is active and has {balance} UZS available!",
        "RU": "Vasha karta {card} aktivna i na ney dostupno {balance} UZS!",
    }
    template = templates.get(lang.upper(), templates["UZ"])
    return template.format(card=mask_card_number(card_number), balance=f"{balance:,.2f}")


def send_message(message: str, chat_id: int | None = None) -> dict[str, object]:
    target_chat_id = chat_id or settings.TELEGRAM_CHAT_ID
    results = notify_admins(message) if chat_id is None else []
    if chat_id is not None:
        from TG_bot.services import send_text

        result = send_text(target_chat_id, message)
        logger.info("telegram.send chat_id=%s message=%s", target_chat_id, message)
        return {"sent": bool(result.get("ok")), "chat_id": target_chat_id, "message": message}
    logger.info("telegram.broadcast results=%s message=%s", results, message)
    return {"sent": bool(results), "chat_id": target_chat_id, "message": message}
