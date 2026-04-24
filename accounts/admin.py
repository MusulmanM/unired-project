from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Security", {"fields": ("secret", "allowed_admin_ips")}),
    )
    list_display = ("username", "email", "is_staff", "is_active")
