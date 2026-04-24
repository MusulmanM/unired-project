"""Tests for transfer RPC and security flows."""

from __future__ import annotations

import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from cards.models import Card
from cards.utils import card_fingerprint, encrypt_card_number, format_phone
from transfers.security import canonical_payload, generate_hash
from transfers.services import card_info
from transfers.models import Transfer


def build_luhn_card(prefix: str) -> str:
    """Generate a valid 16-digit card number from a 15-digit prefix."""
    digits = [int(char) for char in prefix]
    checksum = 0
    parity = (len(digits) + 1) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    check_digit = (10 - checksum % 10) % 10
    return prefix + str(check_digit)


class TransferRpcTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.sender_number = build_luhn_card("860012341234123")
        cls.receiver_number = build_luhn_card("860056781234567")
        cls.sender_card = Card.objects.create(
            encrypted_card_number=encrypt_card_number(cls.sender_number),
            last4=cls.sender_number[-4:],
            card_number_hash=card_fingerprint(cls.sender_number),
            expire="12/28",
            phone=format_phone("+998999730303"),
            status="active",
            balance=Decimal("500000.00"),
        )
        cls.receiver_card = Card.objects.create(
            encrypted_card_number=encrypt_card_number(cls.receiver_number),
            last4=cls.receiver_number[-4:],
            card_number_hash=card_fingerprint(cls.receiver_number),
            expire="11/29",
            phone=format_phone("+998901112233"),
            status="active",
            balance=Decimal("1000.00"),
        )
        cls.user = get_user_model().objects.create_user(
            username="client1",
            password="secret12345",
            secret="rpc-secret",
        )

    def setUp(self):
        self.client = Client()


    def test_card_info_service_returns_masked_payload(self):
        result = card_info(card_number=self.sender_number, expiry="12/28")
        self.assertEqual(result["card_status"], "active")
        self.assertTrue(result["masked_card"].startswith(self.sender_number[:6]))


    def test_rpc_transfer_create_confirm_and_state(self):
        create_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "transfer.create",
            "params": {
                "ext_id": "tr-001",
                "sender_card_number": self.sender_number,
                "sender_card_expiry": "12/28",
                "receiver_card_number": self.receiver_number,
                "sending_amount": "15000.00",
                "currency": "643",
            },
        }
        create_response = self.client.post(
            "/api/rpc/",
            data=json.dumps(create_payload),
            content_type="application/json",
        )
        self.assertEqual(create_response.status_code, 200)
        self.assertEqual(create_response.json()["result"]["state"], "created")

        transfer = Transfer.objects.get(ext_id="tr-001")
        confirm_payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "transfer.confirm",
            "params": {"ext_id": "tr-001", "otp": transfer.otp},
        }
        confirm_response = self.client.post(
            "/api/rpc/",
            data=json.dumps(confirm_payload),
            content_type="application/json",
        )
        self.assertEqual(confirm_response.status_code, 200)
        self.assertEqual(confirm_response.json()["result"]["state"], "confirmed")

    def test_invalid_signature_is_blocked(self):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "transfer.state", "params": {"ext_id": "missing"}}
        response = self.client.post(
            "/api/rpc/",
            data=json.dumps(payload),
            content_type="application/json",
            **{
                "HTTP_X_CLIENT_USERNAME": self.user.username,
                "HTTP_REQUEST_SIGN": "invalid-signature",
            },
        )
        self.assertEqual(response.status_code, 403)


    def test_valid_signature_is_accepted(self):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "transfer.state", "params": {"ext_id": "missing"}}
        signature = generate_hash(canonical_payload(payload), self.user.secret)
        response = self.client.post(
            "/api/rpc/",
            data=json.dumps(payload),
            content_type="application/json",
            **{
                "HTTP_X_CLIENT_USERNAME": self.user.username,
                "HTTP_REQUEST_SIGN": signature,
            },
        )
        self.assertEqual(response.status_code, 200)
