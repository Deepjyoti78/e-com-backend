# labs/api/permissions.py
from rest_framework.permissions import BasePermission

class IsBookingOwner(BasePermission):
    """
    Allows access only to the customer who made the booking.
    """
    def has_object_permission(self, request, view, obj):
        return obj.customer == request.user