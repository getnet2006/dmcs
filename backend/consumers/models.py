from django.conf import settings
from django.db import models
from django.db.models import Q
from APICatalog.models import APICatalog
from documents.models import Document


class ConsumerStage(models.TextChoices):
    INITIATION = "Initiation", "Initiation"
    BRD_Document = "BRD_Document_Submission", "BRDDocumentSubmission"
    VPN_Setup = "VPN_Setup", "VPN_Setup"
    UAT_Development = "UAT_Development", "UAT_Development"
    UAT_Testing = "UAT_Testing", "UAT_Testing"
    UAT_Signoff = "UAT_Signoff", "UAT_Signoff"
    INSA_Certificate = "INAS_Certificate", "INAS_Certificate"
    PRODUCTION = "Production", "Production"


STAGE_COMPLETION_PERCENTAGE = {
    ConsumerStage.INITIATION: 0,
    ConsumerStage.BRD_Document: 10,
    ConsumerStage.VPN_Setup: 20,
    ConsumerStage.UAT_Development: 30,
    ConsumerStage.UAT_Testing: 50,
    ConsumerStage.UAT_Signoff: 90,
    ConsumerStage.INSA_Certificate: 95,
    ConsumerStage.PRODUCTION: 100,
}


class Consumer(models.Model):
    CONSUMER_TYPES = (
        ("External", "External"),
        ("Internal", "Internal"),
    )

    name = models.CharField(max_length=255)
    consumer_type = models.CharField(max_length=20, choices=CONSUMER_TYPES)
    email = models.EmailField()
    phone = models.CharField(max_length=50)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="assigned_consumers",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    apis = models.ManyToManyField(APICatalog, related_name="consumers", blank=True)
    documents = models.ManyToManyField(Document, related_name="consumers", blank=True)

    current_stage = models.CharField(
        max_length=30,
        choices=ConsumerStage.choices,
        default=ConsumerStage.INITIATION,
    )

    def __str__(self):
        return self.name

    @property
    def completion_percentage(self):
        return STAGE_COMPLETION_PERCENTAGE.get(self.current_stage, 0)

    def change_stage(self, new_stage, user, note=""):
        if new_stage == self.current_stage:
            return

        if new_stage not in ConsumerStage.values:
            raise ValueError(f"Invalid stage: {new_stage}")

        if (
            new_stage != ConsumerStage.INITIATION
            or new_stage != ConsumerStage.PRODUCTION
            or new_stage != ConsumerStage.UAT_Testing
            or new_stage != ConsumerStage.UAT_Development
            or new_stage != ConsumerStage.VPN_Setup
        ):
            keywords = new_stage.split("_")
            query = Q()
            for keyword in keywords:
                query |= Q(category__icontains=keyword)

            if not self.documents.filter(query).exists():
                raise ValueError(
                    f"Cannot move to '{new_stage}' — no document with a category "
                    f"matching '{new_stage}' has been added to this consumer yet."
                )

        old_stage = self.current_stage
        self.current_stage = new_stage
        self.save(update_fields=["current_stage", "updated_at"])

        ConsumerStageHistory.objects.create(
            consumer=self,
            from_stage=old_stage,
            to_stage=new_stage,
            changed_by=user,
            note=note,
        )

    def update_latest_stage_note(self, note):
        """
        Update the note on the most recent stage history entry,
        without changing the current stage or creating a new entry.
        """
        latest_entry = self.stage_history.first()  # ordering = ["-changed_at"]
        if latest_entry is None:
            raise ValueError("No stage history exists for this consumer yet.")

        latest_entry.note = note
        latest_entry.save(update_fields=["note"])
        return latest_entry

    def register_initial_stage(self, user):
        """Call once, right after creation, to log the starting stage."""
        ConsumerStageHistory.objects.create(
            consumer=self,
            from_stage=None,
            to_stage=self.current_stage,
            changed_by=user,
            note="Consumer created",
        )

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("add_document_to_consumer", "Can add document to consumer"),
            ("add_apis_to_consumer", "Can add APIs to consumer"),
            ("change_consumer_stage", "Can change consumer stage"),
        ]


class ConsumerStageHistory(models.Model):
    consumer = models.ForeignKey(
        Consumer, on_delete=models.CASCADE, related_name="stage_history"
    )
    from_stage = models.CharField(
        max_length=30, choices=ConsumerStage.choices, null=True, blank=True
    )
    to_stage = models.CharField(max_length=30, choices=ConsumerStage.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    changed_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-changed_at"]
        db_table = "ConsumerStageHistory"

    def __str__(self):
        return f"{self.consumer}: {self.from_stage} → {self.to_stage}"
