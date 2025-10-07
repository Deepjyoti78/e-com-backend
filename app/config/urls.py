from django.contrib import admin
from django.urls import path, include
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from django.conf import settings
from django.conf.urls.static import static

schema_view = get_schema_view(
   openapi.Info(
      title="OTP API",
      default_version="v1",
      description="API documentation for OTP authentication system",
      terms_of_service="https://yourdomain.com/terms/",
      contact=openapi.Contact(email="support@yourdomain.com"),
      license=openapi.License(name="BSD License"),
   ),
   public=True,
   permission_classes=[],
   url='https://medilab.instaviv.com' if not settings.DEBUG else 'http://localhost:9005'
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/otp/", include("otp.api.urls")),
    path("api/accounts/", include("accounts.api.urls")),
    path("api/store/", include("store.api.urls")),
    path("api/orders/", include("orders.api.urls")),
    path("swagger/", schema_view.with_ui("swagger", cache_timeout=0), name="schema-swagger-ui"),
    path("api/token/", include("tokens.api.urls")),

    # --- Delivery Boy Portal URLs ---
    path('api/delivery/', include('delivery.urls')),
    path('api/delivery/token/', TokenObtainPairView.as_view(), name='delivery_token_obtain_pair'),
    path('api/delivery/token/refresh/', TokenRefreshView.as_view(), name='delivery_token_refresh'),

    # --- Coupon Module URLs ---
    path('api/coupons/', include('coupons.api.urls')), # <<< ADD THIS LINE
     path('api/labs/', include('labs.api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)