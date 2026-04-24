from __future__ import annotations

from decimal import Decimal

from django.db import models

from .constants import CARD_STATUS_CHOICES


class Card(models.Model):
    encrypted_card_number = models.TextField(unique=True)
    last4 = models.CharField(max_length=4, db_index=True)
    card_number_hash = models.CharField(max_length=64, unique=True, db_index=True)
    owner_name = models.CharField(max_length=120, blank=True)
    expire = models.CharField(max_length=5, db_index=True)
    phone = models.CharField(max_length=13, blank=True, db_index=True)
    status = models.CharField(max_length=10, choices=CARD_STATUS_CHOICES, db_index=True)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    def __str__(self) -> str:
        from .utils import mask_card_number

        return f"{mask_card_number(self.card_number)} ({self.status})"

    @property
    def card_number(self) -> str:
        from .utils import decrypt_card_number

        return decrypt_card_number(self.encrypted_card_number)

    @property
    def masked_card(self) -> str:
        from .utils import mask_card_number

        return mask_card_number(self.card_number)
