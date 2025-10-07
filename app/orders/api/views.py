from decimal import Decimal
from orders.api.serializers import CreateOrderSerializer, OrderDetailSerializer, OrderListSerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from store.models import Cart
from orders.models import Order, OrderItem, Payment
from accounts.models import Address
from coupons.models import Coupon
from django.conf import settings
import razorpay
from django.shortcuts import get_object_or_404


import hmac
import hashlib
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.encoding import force_bytes


from django.core.paginator import Paginator

class CreateOrderAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Create Order",
        operation_description="Place an order using the selected address and payment method.",
        request_body=CreateOrderSerializer,
        responses={
            201: openapi.Response(description="Order successfully created"),
            400: openapi.Response(description="Bad Request"),
            404: openapi.Response(description="Address or Cart not found"),
            500: openapi.Response(description="Server Error"),
        },
    )
    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        address_id = serializer.validated_data["address_id"]
        payment_method = serializer.validated_data["payment_method"]
        coupon_code = serializer.validated_data.get("coupon_code")


        # Validate shipping address
        try:
            shipping_address = Address.objects.get(id=address_id, user=user)
        except Address.DoesNotExist:
            return Response({"error": "Invalid address ID!"}, status=status.HTTP_404_NOT_FOUND)

        # Get user's cart
        try:
            cart = Cart.objects.get(user=user)
        except Cart.DoesNotExist:
            return Response({"error": "Cart not found!"}, status=status.HTTP_404_NOT_FOUND)

        if cart.items.count() == 0:
            return Response({"error": "Cart is empty!"}, status=status.HTTP_400_BAD_REQUEST)

        # Calculate initial total price and ensure it's a Decimal
        cart_total = Decimal(sum(item.subtotal for item in cart.items.all()))

        # --- COUPON LOGIC ---
        final_price = cart_total
        discount_amount = Decimal('0.00')
        coupon_obj = None

        if coupon_code:
            try:
                coupon_obj = Coupon.objects.get(code__iexact=coupon_code)
                if coupon_obj.is_valid() and cart_total >= coupon_obj.min_order_value:
                    if coupon_obj.discount_type == Coupon.DiscountType.PERCENTAGE:
                        discount_amount = (cart_total * coupon_obj.discount_value / Decimal('100')).quantize(Decimal('0.01'))
                    else: # FLAT discount
                        discount_amount = coupon_obj.discount_value
                    
                    final_price = cart_total - discount_amount
                else:
                    coupon_obj = None 
            except Coupon.DoesNotExist:
                pass
        # --- END COUPON LOGIC ---

        # Create order with the final price
        order = Order.objects.create(
            user=user,
            shipping_address=shipping_address,
            total_price=final_price,
            payment_method=payment_method,
            coupon=coupon_obj,
            discount_amount=discount_amount
        )

        # Create order items
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price,
            )

        # Clear cart after placing order
        cart.items.all().delete()

        # If payment method is Razorpay → create Razorpay order
        if payment_method == "RAZORPAY":
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

            payment_data = client.order.create({
                "amount": int(order.total_price * 100),
                "currency": "INR",
                "payment_capture": 1,
            })

            order.razorpay_order_id = payment_data["id"]
            order.save()

            Payment.objects.create(
                user=user,
                order=order,
                payment_method=payment_method,
                amount=order.total_price,
                status="PENDING",
            )

            return Response({
                "success": True,
                "payment_type": "ONLINE",
                "order_id": order.id,
                "razorpay_order_id": payment_data["id"],
                "amount": payment_data["amount"],
                "currency": payment_data["currency"],
                "razorpay_key": settings.RAZORPAY_KEY_ID
            }, status=status.HTTP_201_CREATED)

        # If payment method is COD → no Razorpay, just mark as PENDING
        else:
            Payment.objects.create(
                user=user,
                order=order,
                payment_method=payment_method,
                amount=order.total_price,
                status="PENDING",
            )

            return Response({
                "success": True,
                "payment_type": "COD",
                "order_id": order.id,
                "amount": order.total_price,
                "currency": "INR",
                "message": "Order placed successfully. Pay cash on delivery."
            }, status=status.HTTP_201_CREATED)

# -------------------------------
# USER ORDERS LIST API
# -------------------------------
class UserOrdersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Get User Orders",
        operation_description="Fetch a paginated list of logged-in user's orders.",
        responses={200: openapi.Response(description="Orders fetched successfully")},
    )
    def get(self, request):
        user = request.user
        page = int(request.GET.get("page", 1))
        limit = int(request.GET.get("limit", 5))

        orders_qs = (
            Order.objects.filter(user=user)
            .select_related("shipping_address")
            .prefetch_related("items", "items__product")
            .order_by("-created_at")
        )

        paginator = Paginator(orders_qs, limit)
        orders = paginator.get_page(page)

        serializer = OrderListSerializer(orders, many=True)

        return Response({
            "success": True,
            "total_orders": paginator.count,
            "total_pages": paginator.num_pages,
            "current_page": page,
            "orders": serializer.data,
        }, status=status.HTTP_200_OK)

# -------------------------------
# USER ORDER DETAIL API
# -------------------------------
class UserOrderDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Get Order Details",
        operation_description="Fetch full details of a specific order including items.",
        responses={200: openapi.Response(description="Order details fetched successfully")},
    )
    def get(self, request, order_id):
        user = request.user
        order = get_object_or_404(
            Order.objects.select_related("shipping_address")
            .prefetch_related("items", "items__product"),
            id=order_id,
            user=user
        )
        serializer = OrderDetailSerializer(order)
        return Response({
            "success": True,
            "order": serializer.data
        }, status=status.HTTP_200_OK)

@csrf_exempt
def razorpay_webhook(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    webhook_body = request.body.decode("utf-8")
    webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET

    received_signature = request.headers.get("X-Razorpay-Signature")
    generated_signature = hmac.new(
        key=force_bytes(webhook_secret),
        msg=force_bytes(webhook_body),
        digestmod=hashlib.sha256
    ).hexdigest()

    if received_signature != generated_signature:
        return JsonResponse({"error": "Invalid signature"}, status=400)

    payload = json.loads(webhook_body)
    event = payload.get("event")
    payment_data = payload.get("payload", {}).get("payment", {}).get("entity", {})

    razorpay_payment_id = payment_data.get("id")
    order_id = payment_data.get("order_id")

    try:
        # It's safer to find the order via razorpay_order_id and then get the payment
        order = Order.objects.get(razorpay_order_id=order_id)
        payment = order.payment
    except (Order.DoesNotExist, Payment.DoesNotExist):
        return JsonResponse({"error": "Order or Payment not found"}, status=404)

    if event == "payment.captured":
        payment.status = "SUCCESS"
        payment.payment_id = razorpay_payment_id
        payment.save()

        order.is_paid = True
        order.status = "PAID"
        order.save()

    elif event == "payment.failed":
        payment.status = "FAILED"
        payment.payment_id = razorpay_payment_id
        payment.save()

        order.status = "FAILED"
        order.save()

    return JsonResponse({"status": "ok"}, status=200)