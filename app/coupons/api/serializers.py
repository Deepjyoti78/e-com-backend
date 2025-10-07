# in coupons/api/serializers.py

from rest_framework import serializers
from coupons.models import Coupon

class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = '__all__'
        read_only_fields = ['created_at']

class ApplyCouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)

# <<< ADD THIS NEW SERIALIZER
class CartTotalSerializer(serializers.Serializer):
    cart_total = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)