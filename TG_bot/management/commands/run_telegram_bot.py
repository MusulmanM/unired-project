import time

from django.core.management.base import BaseCommand

from TG_bot.models import TelegramBotState
from TG_bot.services import call_telegram_api, handle_update, set_bot_commands
from django.conf import settings


class Command(BaseCommand):
    help = "Run Telegram bot polling and register chats in the main database."

    def add_arguments(self, parser):
        parser.add_argument("--timeout", type=int, default=20)
        parser.add_argument("--sleep", type=float, default=1.0)

    def handle(self, *args, **options):
        state, _ = TelegramBotState.objects.get_or_create(name="default")
        timeout = options["timeout"]
        sleep_seconds = options["sleep"]
        me = call_telegram_api("getMe", {})

        if not me.get("ok"):
            self.stdout.write(self.style.ERROR(f"Telegram getMe failed: {me.get('description', 'unknown error')}"))
            return

        actual_username = ((me.get("result") or {}).get("username") or "").strip()
        expected_username = settings.TELEGRAM_BOT_USERNAME.strip()
        self.stdout.write(self.style.SUCCESS(f"Telegram bot polling started for @{actual_username}."))
        if expected_username and actual_username.lower() != expected_username.lower():
            self.stdout.write(
                self.style.WARNING(
                    f"Configured TELEGRAM_BOT_USERNAME=@{expected_username}, but token belongs to @{actual_username}."
                )
            )
        commands_result = set_bot_commands()
        if commands_result.get("ok"):
            self.stdout.write(self.style.SUCCESS("Telegram bot commands set successfully."))
        while True:
            response = call_telegram_api(
                "getUpdates",
                {
                    "offset": state.last_update_id + 1,
                    "timeout": timeout,
                },
            )
            for update in response.get("result", []):
                handle_update(update)
                state.last_update_id = update["update_id"]
                state.save(update_fields=["last_update_id", "updated_at"])
            time.sleep(sleep_seconds)
