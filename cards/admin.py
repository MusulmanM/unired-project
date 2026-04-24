from __future__ import annotations

from django.contrib import admin, messages
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse

from .forms import CardImportForm
from .models import Card
from .services import import_cards_from_excel
from .utils import format_card_number, format_phone


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    change_list_template = "admin/cards/card/change_list.html"
    list_display = ("formatted_card_number", "expire", "formatted_phone", "status", "balance")
    list_filter = ("status", "expire", "phone", "balance")
    search_fields = ("card_number_hash", "phone", "last4")

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("import-excel/", self.admin_site.admin_view(self.import_excel_view), name="cards_card_import_excel"),
        ]
        return custom_urls + urls

    def formatted_card_number(self, obj: Card) -> str:
        return format_card_number(obj.card_number)

    def formatted_phone(self, obj: Card) -> str:
        return format_phone(obj.phone) if obj.phone else ""

    def import_excel_view(self, request: HttpRequest):
        if request.method == "POST":
            form = CardImportForm(request.POST, request.FILES)
            if form.is_valid():
                result = import_cards_from_excel(form.cleaned_data["file"])
                self.message_user(request, f"Imported {result.imported} card rows.", level=messages.SUCCESS)
                for error in result.errors:
                    self.message_user(request, error, level=messages.ERROR)
                return HttpResponseRedirect(reverse("admin:cards_card_changelist"))
        else:
            form = CardImportForm()
        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "form": form,
            "title": "Import cards from Excel",
        }
        return render(request, "admin/cards/card/import_cards.html", context)
