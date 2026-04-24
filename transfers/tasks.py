from __future__ import annotations

from celery import shared_task

from .services import report_summary, send_telegram_message


@shared_task
def send_transfer_summary() -> dict[str, object]:
    message = report_summary()
    return send_telegram_message(phone="+998000000000", message=message)
