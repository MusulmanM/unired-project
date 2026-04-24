from __future__ import annotations

import json
import logging
import time
from functools import wraps

from cards.utils import mask_card_number, mask_phone

logger = logging.getLogger("transfers")


def sanitize_payload(payload: dict) -> dict:
    sanitized = {}
    for key, value in payload.items():
        text = str(value)
        if "card_number" in key and text:
            try:
                sanitized[key] = mask_card_number(text)
            except Exception:
                sanitized[key] = "***masked-card***"
        elif "phone" in key and text:
            try:
                sanitized[key] = mask_phone(text)
            except Exception:
                sanitized[key] = "***masked-phone***"
        elif key == "otp" and text:
            sanitized[key] = "*****"
        else:
            sanitized[key] = value
    return sanitized


def log_rpc_call(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        request = args[0] if args else None
        started = time.perf_counter()
        response = func(*args, **kwargs)
        elapsed = (time.perf_counter() - started) * 1000
        ip = getattr(request, "client_ip", "unknown")
        ext_id = kwargs.get("ext_id", "")
        logger.info(
            "rpc_call func=%s ip=%s ext_id=%s body=%s response=%s duration_ms=%.2f",
            func.__name__,
            ip,
            ext_id,
            json.dumps(sanitize_payload(kwargs), default=str),
            repr(response),
            elapsed,
        )
        return response

    return wrapper
