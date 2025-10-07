# in delivery/views.py

from rest_framework import generics, permissions
from orders.models import Order
from .serializers import AssignedOrderSerializer, OrderStatusUpdateSerializer
from .permissions import IsAssignedDeliveryPerson

class AssignedOrdersListView(generics.ListAPIView):
    """
    API endpoint to view orders currently assigned to the logged-in delivery person.
    Filters for orders that are not yet delivered or cancelled.
    """
    serializer_class = AssignedOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(
            delivery_person=user.delivery_profile
        ).exclude(status__in=['DELIVERED', 'CANCELLED'])

class OrderStatusUpdateView(generics.UpdateAPIView):
    """
    API endpoint for a delivery person to update the status of an assigned order.
    Uses IsAssignedDeliveryPerson permission to ensure they can only update their own orders.
    """
    queryset = Order.objects.all()
    serializer_class = OrderStatusUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsAssignedDeliveryPerson]

class DeliveryHistoryListView(generics.ListAPIView):
    """
    API endpoint for a delivery person to view their history of completed deliveries.
    """
    serializer_class = AssignedOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(
            delivery_person=user.delivery_profile,
            status='DELIVERED'
        )