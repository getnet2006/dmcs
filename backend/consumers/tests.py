from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from APICatalog.models import APICatalog
from documents.models import Category, Document
from .models import Consumer, ConsumerStage, ConsumerStageHistory

User = get_user_model()


class ConsumerModelTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            password="password",
            first_name="Owner",
            last_name="User",
        )
        self.consumer = Consumer.objects.create(
            name="Acme",
            consumer_type="External",
            email="acme@example.com",
            phone="123456789",
            created_by=self.user,
        )

    def test_completion_percentage_follows_current_stage(self):
        self.assertEqual(self.consumer.current_stage, ConsumerStage.INITIATION)
        self.assertEqual(self.consumer.completion_percentage, 0)

        self.consumer.current_stage = ConsumerStage.UAT_Testing

        self.assertEqual(self.consumer.completion_percentage, 50)

    def test_change_stage_updates_consumer_and_records_history(self):
        self.consumer.change_stage(
            ConsumerStage.VPN_Setup,
            user=self.user,
            note="VPN ready",
        )

        self.consumer.refresh_from_db()
        history = ConsumerStageHistory.objects.get(consumer=self.consumer)

        self.assertEqual(self.consumer.current_stage, ConsumerStage.VPN_Setup)
        self.assertEqual(history.from_stage, ConsumerStage.INITIATION)
        self.assertEqual(history.to_stage, ConsumerStage.VPN_Setup)
        self.assertEqual(history.changed_by, self.user)
        self.assertEqual(history.note, "VPN ready")

    def test_change_stage_does_not_record_history_when_stage_is_unchanged(self):
        self.consumer.change_stage(ConsumerStage.INITIATION, user=self.user)

        self.consumer.refresh_from_db()

        self.assertEqual(self.consumer.current_stage, ConsumerStage.INITIATION)
        self.assertFalse(self.consumer.stage_history.exists())

    def test_change_stage_rejects_invalid_stage(self):
        with self.assertRaises(ValueError):
            self.consumer.change_stage("Unknown", user=self.user)


class ConsumerAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="api-user",
            password="password",
            first_name="API",
            last_name="User",
        )
        self.client.force_authenticate(user=self.user)

    def _consumer_payload(self, **overrides):
        payload = {
            "name": "Acme",
            "consumer_type": "External",
            "email": "acme@example.com",
            "phone": "123456789",
        }
        payload.update(overrides)
        return payload

    def _create_consumer(self, **overrides):
        return Consumer.objects.create(
            created_by=self.user,
            **self._consumer_payload(**overrides),
        )

    def _grant_permission(self, codename):
        permission = Permission.objects.get(codename=codename)
        self.user.user_permissions.add(permission)
        for cache_name in ("_perm_cache", "_user_perm_cache", "_group_perm_cache"):
            if hasattr(self.user, cache_name):
                delattr(self.user, cache_name)

    def _create_document(self, name="BRD"):
        category = Category.objects.create(name="Requirements")
        return Document.objects.create(
            name=name,
            file_type="pdf",
            file_size=1024,
            category=category,
            version="1.0",
            related_entity_id=1,
            file_location="documents/brd.pdf",
        )

    def test_create_consumer_sets_created_by_and_read_only_stage(self):
        url = reverse("consumer-list")
        payload = self._consumer_payload(
            created_by=999,
            current_stage=ConsumerStage.INSA_Certificate,
        )

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        consumer = Consumer.objects.get()
        self.assertEqual(consumer.created_by, self.user)
        self.assertEqual(consumer.current_stage, ConsumerStage.INITIATION)
        self.assertEqual(response.data["name"], "Acme")

    def test_list_consumers_requires_authenticated_user_without_password_reset_flag(
        self,
    ):
        url = reverse("consumer-list")
        self._create_consumer()

        self.user.must_change_password = True
        self.user.save(update_fields=["must_change_password"])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_add_and_remove_apis_requires_permission(self):
        consumer = self._create_consumer()
        api = APICatalog.objects.create(name="Payments", purpose="Payment lookup")
        url = reverse("consumer-add-apis", args=[consumer.pk])

        forbidden_response = self.client.post(url, {"api_ids": [api.pk]}, format="json")
        self.assertEqual(forbidden_response.status_code, status.HTTP_403_FORBIDDEN)

        self._grant_permission("add_apis_to_consumer")
        add_response = self.client.post(url, {"api_ids": [api.pk]}, format="json")

        self.assertEqual(add_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(consumer.apis.values_list("pk", flat=True)), [api.pk])
        self.assertEqual(
            add_response.data["apis"], [{"id": api.pk, "name": "Payments"}]
        )

        remove_url = reverse("consumer-remove-apis", args=[consumer.pk])
        remove_response = self.client.delete(
            remove_url,
            {"api_ids": [api.pk]},
            format="json",
        )

        self.assertEqual(remove_response.status_code, status.HTTP_200_OK)
        self.assertFalse(consumer.apis.exists())

    def test_add_and_remove_documents_requires_permission(self):
        consumer = self._create_consumer()
        document = self._create_document()
        url = reverse("consumer-add-documents", args=[consumer.pk])

        forbidden_response = self.client.post(
            url,
            {"document_ids": [document.pk]},
            format="json",
        )
        self.assertEqual(forbidden_response.status_code, status.HTTP_403_FORBIDDEN)

        self._grant_permission("add_document_to_consumer")
        add_response = self.client.post(
            url,
            {"document_ids": [document.pk]},
            format="json",
        )

        self.assertEqual(add_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            list(consumer.documents.values_list("pk", flat=True)),
            [document.pk],
        )
        self.assertEqual(
            add_response.data["documents"],
            [{"id": document.pk, "name": "BRD"}],
        )

        remove_url = reverse("consumer-remove-documents", args=[consumer.pk])
        remove_response = self.client.delete(
            remove_url,
            {"document_ids": [document.pk]},
            format="json",
        )

        self.assertEqual(remove_response.status_code, status.HTTP_200_OK)
        self.assertFalse(consumer.documents.exists())

    def test_change_stage_requires_permission_and_records_history(self):
        consumer = self._create_consumer()
        url = reverse("consumer-change-stage", args=[consumer.pk])
        payload = {"stage": ConsumerStage.UAT_Development, "note": "Build started"}

        forbidden_response = self.client.post(url, payload, format="json")
        self.assertEqual(forbidden_response.status_code, status.HTTP_403_FORBIDDEN)

        self._grant_permission("change_consumer_stage")
        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["current_stage"], ConsumerStage.UAT_Development)
        self.assertEqual(response.data["completion_percentage"], 30)

        consumer.refresh_from_db()
        history = consumer.stage_history.get()
        self.assertEqual(consumer.current_stage, ConsumerStage.UAT_Development)
        self.assertEqual(history.from_stage, ConsumerStage.INITIATION)
        self.assertEqual(history.to_stage, ConsumerStage.UAT_Development)
        self.assertEqual(history.changed_by, self.user)
        self.assertEqual(history.note, "Build started")

    def test_stage_history_endpoint_returns_transition_history(self):
        consumer = self._create_consumer()
        consumer.change_stage(ConsumerStage.UAT_Signoff, user=self.user, note="Signed")
        url = reverse("consumer-stage-history", args=[consumer.pk])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["from_stage"], ConsumerStage.INITIATION)
        self.assertEqual(response.data[0]["to_stage"], ConsumerStage.UAT_Signoff)
        self.assertEqual(response.data[0]["changed_by"], self.user.username)
        self.assertEqual(response.data[0]["note"], "Signed")

    def test_stages_endpoint_returns_all_available_stages(self):
        url = reverse("consumer-stages")

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [stage["value"] for stage in response.data],
            list(ConsumerStage.values),
        )
