from django.db import models


class TelegramChat(models.Model):
    username = models.CharField(max_length=150, blank=True, db_index=True)
    chat_id = models.BigIntegerField(unique=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    is_admin = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    def __str__(self) -> str:
        return self.username or str(self.chat_id)


class TelegramBotState(models.Model):
    name = models.CharField(max_length=50, unique=True, default="default")
    last_update_id = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name
