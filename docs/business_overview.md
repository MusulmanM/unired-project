# Business Overview

This backend simulates a card and transfer processing service for internship practice.

## Modules

- `accounts`: custom users with request-signing secret and admin IP allow-list
- `cards`: card import, export, admin tools, formatting, encryption, and notification helpers
- `transfers`: JSON-RPC methods, OTP flow, transfer history, logging, caching, and scheduled reports

## Transfer Flow

1. Client sends a signed JSON-RPC request to `/api/rpc/`.
2. Server validates the payload using serializers.
3. `transfer.create` verifies card state, balance, expiry, and currency.
4. OTP is generated and delivery is simulated through Telegram logging.
5. `transfer.confirm` validates OTP, updates balances, and stores state transitions.
6. Operations are logged with IP, request body, response body, and processing time.

## Query Summary

- Card insights are based on filters over status, balance, phone prefix, and duplicate fingerprints.
- Transfer usage is analyzed with sender/receiver references.
- Export commands generate spreadsheet-ready Excel files for operational review.

## Logs for Analysis

Logs capture:

- client IP
- method name
- ext_id
- masked payload data
- response body
- processing time

This helps reconstruct transfer attempts and debug operational issues without exposing raw secrets.
