import json
import logging
from typing import Any
from urllib import error, parse, request

from django.conf import settings
from django.db.models import QuerySet

from cards.models import Card
from transfers.models import Transfer
from .models import TelegramChat

logger = logging.getLogger("transfers")

WELCOME_INLINE_KEYBOARD = {
    "inline_keyboard": [
        [
            {"text": "Bot holati", "callback_data": "bot_status"},
            {"text": "Oxirgi transferlar", "callback_data": "latest_transfers"},
        ],
        [
            {"text": "Kartalarim", "callback_data": "my_cards"},
            {"text": "Mening ID", "callback_data": "my_id"},
        ],
        [
            {"text": "Admin", "callback_data": "admin_info"},
            {"text": "Yordam", "callback_data": "help"},
        ],
    ]
}


def telegram_api_url(method: str) -> str:
    return f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"


def telegram_enabled() -> bool:
    token = settings.TELEGRAM_BOT_TOKEN
    return bool(token and token != "fake-token")


def call_telegram_api(method: str, payload: dict[str, Any]) -> dict[str, Any]:
    if not telegram_enabled():
        logger.info("telegram.disabled payload=%s", payload)
        return {"ok": False, "description": "Telegram is not configured."}

    data = parse.urlencode(payload).encode()
    req = request.Request(telegram_api_url(method), data=data, method="POST")
    try:
        with request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        logger.warning("telegram.http_error status=%s body=%s", exc.code, body)
        return {"ok": False, "description": body or str(exc)}
    except Exception as exc:
        logger.warning("telegram.error error=%s", exc)
        return {"ok": False, "description": str(exc)}


def register_chat(chat_data: dict[str, Any]) -> TelegramChat:
    username = (chat_data.get("username") or "").lstrip("@")
    first_name = chat_data.get("first_name") or ""
    last_name = chat_data.get("last_name") or ""
    chat, _ = TelegramChat.objects.update_or_create(
        chat_id=chat_data["id"],
        defaults={
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
            "is_admin": username.lower() == settings.TELEGRAM_ADMIN_USERNAME.lower(),
            "is_active": True,
        },
    )
    return chat


def admin_chats():
    queryset = TelegramChat.objects.filter(is_admin=True, is_active=True)
    if queryset.exists():
        return list(queryset)
    if settings.TELEGRAM_CHAT_ID:
        fallback_chat, _ = TelegramChat.objects.get_or_create(
            chat_id=settings.TELEGRAM_CHAT_ID,
            defaults={
                "username": settings.TELEGRAM_ADMIN_USERNAME,
                "is_admin": True,
                "is_active": True,
            },
        )
        return [fallback_chat]
    return []


def send_text(chat_id: int, text: str) -> dict[str, Any]:
    return call_telegram_api("sendMessage", {"chat_id": chat_id, "text": text})


def send_message(chat_id: int, text: str, reply_markup: dict[str, Any] | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    return call_telegram_api("sendMessage", payload)


def answer_callback_query(callback_query_id: str) -> dict[str, Any]:
    return call_telegram_api("answerCallbackQuery", {"callback_query_id": callback_query_id})


def set_bot_commands() -> dict[str, Any]:
    commands = [
        {"command": "start", "description": "Botni ishga tushirish"},
        {"command": "help", "description": "Yordam va komandalar"},
        {"command": "whoami", "description": "Chat ID va username"},
        {"command": "stats", "description": "Bot statistikasi"},
        {"command": "latest", "description": "Oxirgi transferlar"},
    ]
    return call_telegram_api("setMyCommands", {"commands": json.dumps(commands, ensure_ascii=False)})


def notify_admins(text: str) -> list[dict[str, Any]]:
    results = []
    for chat in admin_chats():
        result = send_text(chat.chat_id, text)
        result["chat_id"] = chat.chat_id
        results.append(result)
    if not results:
        logger.info("telegram.no_admin_chat text=%s", text)
    return results


def stats_text() -> str:
    return (
        "Fintech bot holati\n"
        f"Bot: @{settings.TELEGRAM_BOT_USERNAME}\n"
        f"Admin: @{settings.TELEGRAM_ADMIN_USERNAME}\n"
        f"Kartalar: {Card.objects.count()}\n"
        f"Transferlar: {Transfer.objects.count()}\n"
        f"Admin chatlar: {TelegramChat.objects.filter(is_admin=True, is_active=True).count()}"
    )


def mask_owner_name(name: str) -> str:
    value = (name or "").strip()
    if not value:
        value = "Mijoz"
    return f"{value[:1]}***"


def short_masked_card(card: Card) -> str:
    return f"*******{card.last4}"


def my_cards_text(chat: TelegramChat, limit: int = 5) -> str:
    cards: QuerySet[Card] = Card.objects.order_by("-updated_at")[:limit]
    if not cards:
        return "Bazadan karta topilmadi."
    lines = ["Bazadagi kartalar:"]
    fallback_name = chat.first_name or "Mijoz"
    for index, card in enumerate(cards, start=1):
        owner_name = mask_owner_name(card.owner_name or fallback_name)
        lines.append(f"{index}. {short_masked_card(card)}")
        lines.append(f"Karta egasi: {owner_name}")
    return "\n".join(lines)


def latest_transfers_text(limit: int = 5) -> str:
    transfers: QuerySet[Transfer] = Transfer.objects.order_by("-created_at")[:limit]
    if not transfers:
        return "Hozircha transferlar yo'q."
    lines = ["Oxirgi transferlar:"]
    for transfer in transfers:
        lines.append(
            f"{transfer.ext_id} | {transfer.state} | {transfer.sending_amount:.2f} {transfer.currency}"
        )
    return "\n".join(lines)


def help_text() -> str:
    return (
        "Quyidagi inline tugmalar orqali ishlating:\n"
        "Bot holati\n"
        "Oxirgi transferlar\n"
        "Kartalarim\n"
        "Mening ID\n"
        "Admin"
    )


def admin_text() -> str:
    return (
        f"Admin: @{settings.TELEGRAM_ADMIN_USERNAME}\n"
        "Bot saytdagi transfer create/confirm/cancel bo'lganda xabar yuboradi.\n"
        "Avval botga /start yuboring."
    )


def dispatch_text_action(chat: TelegramChat, text: str) -> None:
    normalized = text.strip().lower()
    if normalized in {"/start", "start"}:
        if chat.is_admin:
            reply = (
                f"Salom, @{chat.username}.\n"
                "Bot muvaffaqiyatli ulandi.\n"
                "Saytda transfer yaratilsa, tasdiqlansa yoki bekor qilinsa sizga shu yerga xabar yuboraman."
            )
        else:
            reply = (
                "Salom.\n"
                "Bu bot transfer bildirishnomalari uchun ishlaydi.\n"
                f"Admin: @{settings.TELEGRAM_ADMIN_USERNAME}"
            )
        send_message(
            chat.chat_id,
            f"{reply}\n\nQuyidagi bo'limlardan birini tanlang:",
            reply_markup=WELCOME_INLINE_KEYBOARD,
        )
    elif normalized in {"/whoami", "mening id", "my id"}:
        send_message(
            chat.chat_id,
            f"chat_id: {chat.chat_id}\nusername: @{chat.username or 'unknown'}\nis_admin: {chat.is_admin}",
            reply_markup=WELCOME_INLINE_KEYBOARD,
        )
    elif normalized in {"/help", "yordam", "help"}:
        send_message(chat.chat_id, help_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif normalized in {"/stats", "bot holati", "status"}:
        send_message(chat.chat_id, stats_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif normalized in {"/latest", "oxirgi transferlar", "latest"}:
        send_message(chat.chat_id, latest_transfers_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif normalized in {"admin"}:
        send_message(chat.chat_id, admin_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    else:
        send_message(chat.chat_id, "Buyruq topilmadi. Yordam uchun /help yuboring.", reply_markup=WELCOME_INLINE_KEYBOARD)


def handle_callback_query(callback_query: dict[str, Any]) -> None:
    callback_id = callback_query.get("id")
    from_user = callback_query.get("from") or {}
    data = (callback_query.get("data") or "").strip().lower()
    if not from_user or not data:
        return
    chat = register_chat(from_user)
    answer_callback_query(callback_id)
    if data == "bot_status":
        send_message(chat.chat_id, stats_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif data == "latest_transfers":
        send_message(chat.chat_id, latest_transfers_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif data == "my_cards":
        send_message(chat.chat_id, my_cards_text(chat), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif data == "my_id":
        send_message(
            chat.chat_id,
            f"chat_id: {chat.chat_id}\nusername: @{chat.username or 'unknown'}\nis_admin: {chat.is_admin}",
            reply_markup=WELCOME_INLINE_KEYBOARD,
        )
    elif data == "admin_info":
        send_message(chat.chat_id, admin_text(), reply_markup=WELCOME_INLINE_KEYBOARD)
    elif data == "help":
        send_message(chat.chat_id, help_text(), reply_markup=WELCOME_INLINE_KEYBOARD)


def handle_update(update: dict[str, Any]) -> None:
    callback_query = update.get("callback_query") or {}
    if callback_query:
        handle_callback_query(callback_query)
        return

    message = update.get("message") or {}
    from_user = message.get("from") or {}
    text = (message.get("text") or "").strip()
    if not from_user or not text:
        return

    chat = register_chat(from_user)
    dispatch_text_action(chat, text)
