from rest_framework import serializers
from orders.models import Order
from accounts.models import Address

# A serializer to show the customer's shipping address
class DeliveryAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        # <<< UPDATED THIS LIST TO MATCH YOUR ADDRESS MODEL
        fields = ['name', 'phone', 'address', 'locality', 'city', 'state', 'pincode', 'landmark']

# The main serializer for listing orders assigned to a delivery person
class AssignedOrderSerializer(serializers.ModelSerializer):
    shipping_address = DeliveryAddressSerializer(read_only=True)
    
    class Meta:
        model = Order
        # Define which fields to show the delivery person
        fields = ['id', 'status', 'shipping_address', 'total_price', 'payment_method']

# A specific serializer for updating only the order's status
class OrderStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['status']

    def validate_status(self, value):
        # Ensure the delivery person can only set specific statuses
        allowed_statuses = ['SHIPPED', 'DELIVERED']
        if value.upper() not in allowed_statuses:
            raise serializers.ValidationError(f"Status can only be updated to one of: {allowed_statuses}")
        return value