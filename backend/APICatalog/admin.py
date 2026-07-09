from django.contrib import admin
from .models import APICatalog


@admin.register(APICatalog)
class APICatalogAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "purpose", "created_at", "updated_at")
    search_fields = ("name", "purpose")
    list_filter = ("created_at", "updated_at")
    ordering = ("-created_at",)
