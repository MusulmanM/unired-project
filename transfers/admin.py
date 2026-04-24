from django.contrib import admin

from .models import Error, Transfer


@admin.register(Error)
class ErrorAdmin(admin.ModelAdmin):
    list_display = ("code", "en", "ru", "uz")
    search_fields = ("code", "en", "ru", "uz")


@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):
    list_display = ("ext_id", "state", "currency", "sending_amount", "receiving_amount", "try_count", "created_at")
    list_filter = ("state", "currency", "created_at")
    search_fields = ("ext_id", "sender_phone", "receiver_phone")
