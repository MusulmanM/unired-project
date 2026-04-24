from __future__ import annotations

import hashlib
import hmac
import json

from accounts.models import User


def canonical_payload(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def generate_hash(payload: str, secret: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def verify_signature(username: str, payload: dict, request_sign: str) -> bool:
    if not username or not request_sign:
        return False
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return False
    expected = generate_hash(canonical_payload(payload), user.secret)
    return hmac.compare_digest(expected, request_sign)
