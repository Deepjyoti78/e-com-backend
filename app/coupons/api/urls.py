# in coupons/api/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CouponAdminViewSet, ApplyCouponView

# Create a router for the admin-only coupon management
router = DefaultRouter()
router.register(r'manage', CouponAdminViewSet, basename='coupon-admin')

urlpatterns = [
    # URL for customers to apply a coupon
    path('apply/', ApplyCouponView.as_view(), name='apply-coupon'),

    # Includes all the admin URLs (list, create, update, etc.)
    path('', include(router.urls)),
]