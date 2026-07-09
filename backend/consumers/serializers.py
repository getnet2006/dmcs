from rest_framework import serializers
from .models import Consumer, ConsumerStage, ConsumerStageHistory
from APICatalog.models import APICatalog
from documents.models import Document
from account.models import User


class APINestedSerializer(serializers.ModelSerializer):
    class Meta:
        model = APICatalog
        fields = ["id", "name"]


class UserNestedSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["username"]

    def to_representation(self, instance):
        # Return the username instead of a dict with 'username' key
        return instance.username


class DocumentNestedSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = Document
        fields = ["id", "name"]


class ConsumerSerializer(serializers.ModelSerializer):
    completion_percentage = serializers.ReadOnlyField()
    apis = APINestedSerializer(many=True, read_only=True)
    documents = DocumentNestedSerializer(many=True, read_only=True)
    assigned_to = UserNestedSerializer(read_only=True)
    created_by = UserNestedSerializer(read_only=True)

    class Meta:
        model = Consumer
        fields = [
            "id",
            "name",
            "consumer_type",
            "email",
            "phone",
            "created_by",
            "assigned_to",
            "created_at",
            "updated_at",
            "current_stage",
            "completion_percentage",
            "apis",
            "documents",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at", "current_stage"]


class ConsumerCreateSerializer(serializers.ModelSerializer):
    """Used only for creation — no apis/documents/stage here on purpose."""

    class Meta:
        model = Consumer
        fields = ["name", "consumer_type", "email", "phone", "assigned_to"]


# serializers for updating the consumer's limited fields (name, email, phone & consumer_type)
class ConsumerUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Consumer
        fields = ["name", "consumer_type", "email", "phone", "assigned_to"]


class AddAPIsSerializer(serializers.Serializer):
    api_ids = serializers.PrimaryKeyRelatedField(
        queryset=APICatalog.objects.all(), many=True, source="apis"
    )


class AddDocumentsSerializer(serializers.Serializer):
    document_ids = serializers.PrimaryKeyRelatedField(
        queryset=Document.objects.all(), many=True, source="documents"
    )


class ChangeStageSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=ConsumerStage.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ConsumerStageHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.StringRelatedField()

    class Meta:
        model = ConsumerStageHistory
        fields = ["id", "from_stage", "to_stage", "changed_by", "changed_at", "note"]


class UpdateStageNoteSerializer(serializers.ModelSerializer):
    note = serializers.CharField(required=True, allow_blank=False)

    class Meta:
        model = ConsumerStageHistory
        fields = ["note"]
