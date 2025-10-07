# labs/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'admin/services', views.TestServiceAdminViewSet, basename='admin-service')
router.register(r'admin/slots', views.TimeSlotAdminViewSet, basename='admin-slot')
router.register(r'admin/offers', views.LabTestOfferAdminViewSet, basename='admin-offer') # <<< ADD THIS

urlpatterns = [
    # Customer URLs
    path('featured/', views.FeaturedTestServiceListView.as_view(), name='featured-services'),
    path('services/', views.TestServiceListView.as_view(), name='service-list'),
    path('offers/', views.ActiveOffersListView.as_view(), name='active-offers'), # <<< ADD THIS
    path('slots/available/', views.AvailableTimeSlotsView.as_view(), name='available-slots'),
    path('bookings/create/', views.BookingCreateView.as_view(), name='booking-create'),
    path('bookings/', views.UserBookingListView.as_view(), name='user-booking-list'),
    path('bookings/<int:pk>/', views.UserBookingDetailView.as_view(), name='user-booking-detail'),

    # Admin URLs
    path('admin/bookings/', views.AllBookingsAdminView.as_view(), name='admin-booking-list'),
    path('', include(router.urls)),
]