from django.contrib import admin
from .models import Consumer, ConsumerStageHistory


@admin.register(Consumer)
class ConsumerAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "consumer_type",
        "email",
        "phone",
        "current_stage",
        "created_by",
        "created_at",
        "updated_at",
    )
    search_fields = ("name", "email", "phone")
    ordering = ("-created_at",)


@admin.register(ConsumerStageHistory)
class ConsumerStageHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "consumer",
        "from_stage",
        "to_stage",
        "changed_by",
        "changed_at",
        "note",
    )
    search_fields = ("consumer__name", "from_stage", "to_stage", "changed_by__username")
    ordering = ("-changed_at",)
