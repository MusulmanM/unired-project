from __future__ import annotations

from rest_framework import serializers

from cards.utils import normalize_card_number, normalize_expiry


class CardInfoSerializer(serializers.Serializer):
    card_number = serializers.CharField()
    expiry = serializers.CharField()

    def validate_card_number(self, value: str) -> str:
        return normalize_card_number(value)

    def validate_expiry(self, value: str) -> str:
        return normalize_expiry(value)


class TransferCreateSerializer(serializers.Serializer):
    ext_id = serializers.CharField(max_length=64)
    sender_card_number = serializers.CharField()
    sender_card_expiry = serializers.CharField()
    receiver_card_number = serializers.CharField()
    sending_amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    currency = serializers.ChoiceField(choices=["643", "840"])

    def validate_sender_card_number(self, value: str) -> str:
        return normalize_card_number(value)

    def validate_sender_card_expiry(self, value: str) -> str:
        return normalize_expiry(value)

    def validate_receiver_card_number(self, value: str) -> str:
        return normalize_card_number(value)


class TransferConfirmSerializer(serializers.Serializer):
    ext_id = serializers.CharField(max_length=64)
    otp = serializers.RegexField(r"^\d{6}$")


class TransferCancelSerializer(serializers.Serializer):
    ext_id = serializers.CharField(max_length=64)


class TransferHistorySerializer(serializers.Serializer):
    card_number = serializers.CharField(required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=["created", "confirmed", "cancelled"], required=False)

    def validate_card_number(self, value: str) -> str:
        return normalize_card_number(value)
