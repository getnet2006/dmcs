from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Consumer, ConsumerStage
from .serializers import (
    ConsumerSerializer,
    ConsumerCreateSerializer,
    ConsumerUpdateSerializer,
    AddAPIsSerializer,
    AddDocumentsSerializer,
    ChangeStageSerializer,
    ConsumerStageHistorySerializer,
    UpdateStageNoteSerializer,
)
from .permissions import (
    IsAllowedToAddDocument,
    IsAllowedToAddAPI,
    IsAllowedToChangeStage,
    IsAssignedToConsumer,
)
from account.permissions import MustChangePasswordBeforeAccess


class ConsumerViewSet(viewsets.ModelViewSet):
    queryset = Consumer.objects.all()
    permission_classes = [IsAuthenticated, MustChangePasswordBeforeAccess]

    def get_serializer_class(self):
        if self.action == "create":
            return ConsumerCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return ConsumerUpdateSerializer
        return ConsumerSerializer

    def perform_create(self, serializer):
        assigned_to = serializer.validated_data.get("assigned_to")
        if assigned_to is None:
            assigned_to = self.request.user
        consumer = serializer.save(
            created_by=self.request.user, assigned_to=assigned_to
        )
        consumer.register_initial_stage(user=self.request.user)

    # POST /consumers/{id}/add-apis/
    @action(
        detail=True,
        methods=["post"],
        url_path="add-apis",
        permission_classes=[IsAllowedToAddAPI, IsAssignedToConsumer],
    )
    def add_apis(self, request, pk=None):
        consumer = self.get_object()
        serializer = AddAPIsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        apis = serializer.validated_data["apis"]

        consumer.apis.add(*apis)

        return Response(
            ConsumerSerializer(consumer).data,
            status=status.HTTP_200_OK,
        )

    # DELETE /consumers/{id}/remove-apis/
    @action(
        detail=True,
        methods=["delete"],
        url_path="remove-apis",
        permission_classes=[IsAllowedToAddAPI, IsAssignedToConsumer],
    )
    def remove_apis(self, request, pk=None):
        consumer = self.get_object()
        serializer = AddAPIsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        apis = serializer.validated_data["apis"]

        consumer.apis.remove(*apis)

        return Response(
            ConsumerSerializer(consumer).data,
            status=status.HTTP_200_OK,
        )

    # POST /consumers/{id}/add-documents/
    @action(
        detail=True,
        methods=["post"],
        url_path="add-documents",
        permission_classes=[IsAllowedToAddDocument, IsAssignedToConsumer],
    )
    def add_documents(self, request, pk=None):
        consumer = self.get_object()
        serializer = AddDocumentsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        documents = serializer.validated_data["documents"]

        consumer.documents.add(*documents)

        return Response(
            ConsumerSerializer(consumer).data,
            status=status.HTTP_200_OK,
        )

    # DELETE /consumers/{id}/remove-documents/
    @action(
        detail=True,
        methods=["delete"],
        url_path="remove-documents",
        permission_classes=[IsAllowedToAddDocument],
    )
    def remove_documents(self, request, pk=None):
        consumer = self.get_object()
        serializer = AddDocumentsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        documents = serializer.validated_data["documents"]

        consumer.documents.remove(*documents)

        return Response(
            ConsumerSerializer(consumer).data,
            status=status.HTTP_200_OK,
        )

    # POST /consumers/{id}/change-stage/
    @action(
        detail=True,
        methods=["post"],
        url_path="change-stage",
        permission_classes=[IsAllowedToChangeStage, IsAssignedToConsumer],
    )
    def change_stage(self, request, pk=None):
        consumer = self.get_object()
        serializer = ChangeStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_stage = serializer.validated_data["stage"]
        note = " ".join(new_stage.split("_")) + " stage set"

        try:
            consumer.change_stage(new_stage, user=request.user, note=note)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            ConsumerSerializer(consumer).data,
            status=status.HTTP_200_OK,
        )

    # GET /consumers/{id}/stage-history/
    @action(detail=True, methods=["get"], url_path="stage-history")
    def stage_history(self, request, pk=None):
        consumer = self.get_object()
        history = consumer.stage_history.all()
        return Response(ConsumerStageHistorySerializer(history, many=True).data)

    # GET /consumers/stages/
    @action(detail=False, methods=["get"], url_path="stages")
    def stages(self, request):
        data = [{"value": stage.value, "label": stage.label} for stage in ConsumerStage]
        return Response(data)

    # PATCH /consumers/{id}/update-stage-note/
    @action(
        detail=True,
        methods=["patch"],
        url_path="update-stage-note",
        permission_classes=[IsAllowedToChangeStage, IsAssignedToConsumer],
    )
    def update_stage_note(self, request, pk=None):
        consumer = self.get_object()
        serializer = UpdateStageNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            updated_entry = consumer.update_latest_stage_note(
                serializer.validated_data["note"]
            )
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            ConsumerStageHistorySerializer(updated_entry).data,
            status=status.HTTP_200_OK,
        )
