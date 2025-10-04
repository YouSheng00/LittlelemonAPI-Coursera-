from rest_framework.permissions import BasePermission, SAFE_METHODS

def in_group(user, group_name):
    return user and user.is_authenticated and user.groups.filter(name=group_name).exists()

class IsManager(BasePermission):
    def has_permission(self, request, view):
        return in_group(request.user, 'Manager')

class IsDeliveryCrew(BasePermission):
    def has_permission(self, request, view):
        return in_group(request.user, 'Delivery crew')

class AllowGetOnlyForNonManagers(BasePermission):
    """Allow GET for authenticated users; restrict write to managers only."""
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return in_group(request.user, 'Manager')
