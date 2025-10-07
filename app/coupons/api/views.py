from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from coupons.models import Coupon
from .serializers import CouponSerializer, ApplyCouponSerializer
from django.utils import timezone
from decimal import Decimal
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

class CouponAdminViewSet(viewsets.ModelViewSet):
    """
    Admin endpoint for managing coupons. Only accessible by staff users.
    """
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    permission_classes = [permissions.IsAdminUser]

class ApplyCouponView(APIView):
    """
    Customer endpoint to validate a coupon against their cart total.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'cart_total', 
                openapi.IN_QUERY, 
                description="The total value of the shopping cart.", 
                type=openapi.TYPE_NUMBER,
                required=True
            )
        ],
        request_body=ApplyCouponSerializer
    )
    def post(self, request, *args, **kwargs):
        serializer = ApplyCouponSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        code = serializer.validated_data['code']
        # The frontend should send the current cart total for validation
        cart_total_str = request.query_params.get('cart_total') 
        if not cart_total_str:
            return Response({"detail": "cart_total query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            cart_total = Decimal(cart_total_str)
            coupon = Coupon.objects.get(code__iexact=code)
        except Coupon.DoesNotExist:
            return Response({"detail": "Invalid coupon code."}, status=status.HTTP_404_NOT_FOUND)
        except (ValueError, TypeError):
            return Response({"detail": "Invalid cart_total value."}, status=status.HTTP_400_BAD_REQUEST)

        if not coupon.is_valid():
            return Response({"detail": "Coupon is expired or inactive."}, status=status.HTTP_400_BAD_REQUEST)
        
        if cart_total < coupon.min_order_value:
            return Response({"detail": f"Minimum order value of {coupon.min_order_value} is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Calculate discount
        if coupon.discount_type == Coupon.DiscountType.PERCENTAGE:
            discount_amount = (cart_total * coupon.discount_value / 100).quantize(Decimal('0.01'))
        else: # FLAT discount
            discount_amount = coupon.discount_value
        
        new_total = cart_total - discount_amount
        
        return Response({
            "detail": "Coupon applied successfully.",
            "discount_amount": discount_amount,
            "new_total": new_total
        }, status=status.HTTP_200_OK)