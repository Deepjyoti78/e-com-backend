# in delivery/permissions.py

from rest_framework.permissions import BasePermission

class IsAssignedDeliveryPerson(BasePermission):
    """
    Custom permission to only allow the assigned delivery person to view/edit an order.
    """
    def has_object_permission(self, request, view, obj):
        # Check if the user has a delivery profile and if it matches the order's delivery_person
        return hasattr(request.user, 'delivery_profile') and obj.delivery_person == request.user.delivery_profile