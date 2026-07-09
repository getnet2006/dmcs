from rest_framework import permissions


class IsConsumerOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user


# permission to check if the user has permission to add a document to consumer
class IsAllowedToAddDocument(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.has_perm("consumers.add_document_to_consumer")


class IsAllowedToAddAPI(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.has_perm("consumers.add_apis_to_consumer")


class IsAllowedToChangeStage(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.has_perm("consumers.change_consumer_stage")


class IsAssignedToConsumer(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.assigned_to == request.user
