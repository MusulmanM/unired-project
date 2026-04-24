from __future__ import annotations

import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    secret = models.CharField(max_length=128, default=secrets.token_hex, blank=True)
    allowed_admin_ips = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated IP addresses allowed to access Django admin.",
    )

    def ip_whitelist(self) -> list[str]:
        return [ip.strip() for ip in self.allowed_admin_ips.split(",") if ip.strip()]
