from __future__ import annotations

from decimal import Decimal

from django.db import models


class Error(models.Model):
    code = models.IntegerField(unique=True)
    en = models.CharField(max_length=255)
    ru = models.CharField(max_length=255)
    uz = models.CharField(max_length=255)

    class Meta:
        ordering = ("code",)

    def __str__(self) -> str:
        return f"{self.code}: {self.en}"


class Transfer(models.Model):
    STATE_CREATED = "created"
    STATE_CONFIRMED = "confirmed"
    STATE_CANCELLED = "cancelled"
    STATE_CHOICES = [
        (STATE_CREATED, "Created"),
        (STATE_CONFIRMED, "Confirmed"),
        (STATE_CANCELLED, "Cancelled"),
    ]

    ext_id = models.CharField(max_length=64, unique=True)
    sender_card = models.ForeignKey("cards.Card", related_name="outgoing_transfers", on_delete=models.PROTECT)
    receiver_card = models.ForeignKey("cards.Card", related_name="incoming_transfers", on_delete=models.PROTECT)
    sender_card_expiry = models.CharField(max_length=5)
    sender_phone = models.CharField(max_length=13, blank=True)
    receiver_phone = models.CharField(max_length=13, blank=True)
    sending_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    receiving_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    state = models.CharField(max_length=10, choices=STATE_CHOICES, default=STATE_CREATED, db_index=True)
    try_count = models.PositiveSmallIntegerField(default=0)
    otp = models.CharField(max_length=6)
    otp_expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.ext_id} ({self.state})"
