from rest_framework.permissions import BasePermission


class IsAdminOrOwnerCampaign(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role == request.user.Role.ADMIN:
            return True
        return obj.user == request.user


class IsAdminOrOwnerResult(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        # obj is a ResultatTest instance
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role == request.user.Role.ADMIN:
            return True
        return obj.campaign.user == request.user
