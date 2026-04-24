from django.contrib import admin

from .models import TelegramBotState, TelegramChat


@admin.register(TelegramChat)
class TelegramChatAdmin(admin.ModelAdmin):
    list_display = ("username", "chat_id", "is_admin", "is_active", "updated_at")
    list_filter = ("is_admin", "is_active", "updated_at")
    search_fields = ("username", "chat_id")


@admin.register(TelegramBotState)
class TelegramBotStateAdmin(admin.ModelAdmin):
    list_display = ("name", "last_update_id", "updated_at")
