from __future__ import annotations

import logging
import random
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone
from jsonrpcserver import Error, Success

from cards.models import Card
from cards.utils import card_fingerprint, mask_card_number, mask_phone, send_message
from .models import Transfer

logger = logging.getLogger("transfers")


def generate_otp(length: int = 6) -> str:
    return "".join(str(random.randint(0, 9)) for _ in range(length))


def send_telegram_message(phone: str, message: str, chat_id: int = settings.TELEGRAM_CHAT_ID) -> dict[str, object]:
    return send_message(f"to={mask_phone(phone)} {message}", chat_id=chat_id)


def validate_card(card_number: str) -> bool:
    digits = [int(char) for char in card_number]
    checksum = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def calculate_exchange(amount: Decimal, currency: str) -> Decimal:
    rates = {
        "643": Decimal(str(settings.TRANSFER_RATE_643)),
        "840": Decimal(str(settings.TRANSFER_RATE_840)),
    }
    if currency not in rates:
        raise ValueError("Currency is not supported.")
    return (amount / rates[currency]).quantize(Decimal("0.01"))


def get_transfer_by_ext_id(ext_id: str) -> Transfer:
    return Transfer.objects.get(ext_id=ext_id)


def get_card_or_none(card_number: str) -> Card | None:
    return Card.objects.filter(card_number_hash=card_fingerprint(card_number)).first()


def card_info(*, card_number: str, expiry: str) -> dict[str, object]:
    cache_key = f"card_info:{card_fingerprint(card_number)}:{expiry}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    card = get_card_or_none(card_number)
    if not card or card.expire != expiry:
        raise ValueError("Card not found.")
    payload = {
        "card_status": card.status,
        "balance": f"{card.balance:.2f}",
        "phone": card.phone,
        "masked_card": mask_card_number(card.card_number),
    }
    cache.set(cache_key, payload, timeout=settings.CARD_INFO_CACHE_TTL)
    return payload


def transfer_create(*, ext_id: str, sender_card_number: str, sender_card_expiry: str, receiver_card_number: str, sending_amount: Decimal, currency: str) -> Success | Error:
    if Transfer.objects.filter(ext_id=ext_id).exists():
        return Error(32701, "Ext id already exists")
    sender_card = get_card_or_none(sender_card_number)
    receiver_card = get_card_or_none(receiver_card_number)
    if not sender_card or sender_card.expire != sender_card_expiry:
        return Error(32704, "Card expiry is not valid")
    if not receiver_card:
        return Error(32714, "Receiver card not found")
    if sender_card.status != "active":
        return Error(32705, "Card is not active")
    if sender_card.balance < sending_amount:
        return Error(32702, "Balance is not enough")
    if not sender_card.phone:
        return Error(32703, "SMS service is not bind")
    if sending_amount < Decimal("1000"):
        return Error(32709, "Amount is small")
    if sending_amount > Decimal("1000000000"):
        return Error(32708, "Amount is greater than allowed")
    if not validate_card(sender_card.card_number) or not validate_card(receiver_card.card_number):
        return Error(32706, "Unknown error occurred")
    otp = generate_otp()
    transfer = Transfer.objects.create(
        ext_id=ext_id,
        sender_card=sender_card,
        receiver_card=receiver_card,
        sender_card_expiry=sender_card_expiry,
        sender_phone=sender_card.phone,
        receiver_phone=receiver_card.phone,
        sending_amount=sending_amount,
        currency=currency,
        receiving_amount=calculate_exchange(sending_amount, currency),
        otp=otp,
        otp_expires_at=timezone.now() + timezone.timedelta(seconds=settings.OTP_TTL_SECONDS),
    )
    send_telegram_message(
        sender_card.phone,
        (
            f"Yangi transfer yaratildi.\n"
            f"ext_id: {ext_id}\n"
            f"sender: {sender_card.masked_card}\n"
            f"receiver: {receiver_card.masked_card}\n"
            f"amount: {sending_amount:.2f} {currency}\n"
            f"otp: *****"
        ),
    )
    logger.info("transfer.create ext_id=%s sender=%s receiver=%s", ext_id, sender_card.masked_card, receiver_card.masked_card)
    return Success({"ext_id": transfer.ext_id, "state": transfer.state, "otp_sent": True})


def transfer_confirm(*, ext_id: str, otp: str) -> Success | Error:
    try:
        transfer = get_transfer_by_ext_id(ext_id)
    except Transfer.DoesNotExist:
        return Error(32714, "Method not found")
    if transfer.state != Transfer.STATE_CREATED:
        return Success({"ext_id": transfer.ext_id, "state": transfer.state})
    if timezone.now() > transfer.otp_expires_at:
        return Error(32710, "OTP expired")
    if transfer.try_count >= 3:
        return Error(32711, "Count of try is reached")
    if transfer.otp != otp:
        transfer.try_count += 1
        transfer.save(update_fields=["try_count", "updated_at"])
        left = max(0, 3 - transfer.try_count)
        return Error(32712, f"Incorrect OTP. Attempts left: {left}")
    transfer.state = Transfer.STATE_CONFIRMED
    transfer.confirmed_at = timezone.now()
    transfer.sender_card.balance -= transfer.sending_amount
    transfer.receiver_card.balance += transfer.receiving_amount
    transfer.sender_card.save(update_fields=["balance", "updated_at"])
    transfer.receiver_card.save(update_fields=["balance", "updated_at"])
    transfer.save(update_fields=["state", "confirmed_at", "updated_at"])
    send_telegram_message(
        transfer.sender_phone,
        (
            f"Transfer tasdiqlandi.\n"
            f"ext_id: {transfer.ext_id}\n"
            f"sender: {transfer.sender_card.masked_card}\n"
            f"receiver: {transfer.receiver_card.masked_card}\n"
            f"amount: {transfer.sending_amount:.2f} {transfer.currency}\n"
            f"state: {transfer.state}"
        ),
    )
    return Success({"ext_id": transfer.ext_id, "state": transfer.state})


def transfer_cancel(*, ext_id: str) -> Success | Error:
    try:
        transfer = get_transfer_by_ext_id(ext_id)
    except Transfer.DoesNotExist:
        return Error(32714, "Method not found")
    if transfer.state == Transfer.STATE_CREATED:
        transfer.state = Transfer.STATE_CANCELLED
        transfer.cancelled_at = timezone.now()
        transfer.save(update_fields=["state", "cancelled_at", "updated_at"])
        send_telegram_message(
            transfer.sender_phone,
            (
                f"Transfer bekor qilindi.\n"
                f"ext_id: {transfer.ext_id}\n"
                f"sender: {transfer.sender_card.masked_card}\n"
                f"state: {transfer.state}"
            ),
        )
    return Success({"state": transfer.state})


def transfer_state(*, ext_id: str) -> Success | Error:
    try:
        transfer = get_transfer_by_ext_id(ext_id)
    except Transfer.DoesNotExist:
        return Error(32714, "Method not found")
    return Success({"ext_id": transfer.ext_id, "state": transfer.state})


def transfer_history(*, card_number: str = "", start_date=None, end_date=None, status: str = "") -> Success:
    queryset = Transfer.objects.select_related("sender_card", "receiver_card").all()
    if card_number:
        fingerprint = card_fingerprint(card_number)
        queryset = queryset.filter(
            Q(sender_card__card_number_hash=fingerprint) | Q(receiver_card__card_number_hash=fingerprint)
        )
    if start_date:
        queryset = queryset.filter(created_at__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(created_at__date__lte=end_date)
    if status:
        queryset = queryset.filter(state=status)
    result = [
        {
            "ext_id": transfer.ext_id,
            "sending_amount": f"{transfer.sending_amount:.2f}",
            "state": transfer.state,
            "created_at": transfer.created_at.isoformat(),
        }
        for transfer in queryset
    ]
    return Success(result)


def report_summary() -> str:
    return f"Total cards: {Card.objects.count()}, Total transfers: {Transfer.objects.count()}"
