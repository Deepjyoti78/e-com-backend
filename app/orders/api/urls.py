# in orders/api/urls.py
from django.urls import path
from .views import CreateOrderAPIView, UserOrderDetailAPIView, UserOrdersAPIView, razorpay_webhook

urlpatterns = [
    path("create/", CreateOrderAPIView.as_view(), name="create-order"),
    path("list/", UserOrdersAPIView.as_view(), name="list-orders"),
    path("detail/<int:order_id>/", UserOrderDetailAPIView.as_view(), name="order-detail"),
    path("razorpay-webhook/", razorpay_webhook, name="razorpay-webhook"),
]