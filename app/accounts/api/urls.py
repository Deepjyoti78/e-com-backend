# from django.urls import path,include
# from accounts.api.views import UserRegisterView,ProfileView,UpdateMobileView,AddressViewSet
# from rest_framework.routers import DefaultRouter
# router = DefaultRouter()
# router.register('addresses',
#  AddressViewSet, basename='address')

# urlpatterns = [
#     path("register/", UserRegisterView.as_view(), name="register"),
#     path("update-mobile/", UpdateMobileView.as_view(), name="update_mobile"),
#     path("profile/", ProfileView.as_view(), name="profile"),
#     path('', include(router.urls)),


# ]
# accounts/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router and register our viewsets with it.
router = DefaultRouter()
router.register(r'addresses', views.AddressViewSet, basename='address')

urlpatterns = [
    path("register/", views.UserRegisterView.as_view(), name="user-register"),
    path("profile/", views.ProfileView.as_view(), name="user-profile"),
    path("update-mobile/", views.UpdateMobileView.as_view(), name="update-mobile"),
    
    # --- ADD THIS NEW LINE ---
    path('location/', views.UserDefaultAddressLocationView.as_view(), name='user_default_address_location'),
    
    # The API URLs are now determined automatically by the router.
    path('', include(router.urls)),
]