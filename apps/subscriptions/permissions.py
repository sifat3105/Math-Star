from rest_framework import permissions
from .models import UserSubscription
from rest_framework.response import Response

class IsPremiumUser(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return UserSubscription.objects.filter(user=request.user, is_active=True).exists()

