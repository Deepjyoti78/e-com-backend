from rest_framework import generics, permissions, status, viewsets, serializers
from rest_framework.response import Response
from django.db import transaction
from labs.models import TestService, TimeSlot, LabBooking, LabTestOffer
from .serializers import (
    TestServiceSerializer, TimeSlotSerializer, LabBookingSerializer, 
    BookingCreateSerializer, UserBookingUpdateSerializer, LabTestOfferSerializer
)
from .permissions import IsBookingOwner
from datetime import datetime
from django.utils import timezone
from decimal import Decimal
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .serializers import (
    TestServiceSerializer, TimeSlotSerializer, LabBookingSerializer, 
    BookingCreateSerializer, UserBookingUpdateSerializer, LabTestOfferSerializer,
    FeaturedTestServiceSerializer # <<< ADD THIS IMPORT
)

# --- Customer Facing Views ---

class TestServiceListView(generics.ListAPIView):
    """List all active lab tests and ECG services."""
    queryset = TestService.objects.filter(is_active=True)
    serializer_class = TestServiceSerializer
    permission_classes = [permissions.IsAuthenticated]

class AvailableTimeSlotsView(generics.ListAPIView):
    """
    List available (unbooked) time slots for a given service on a specific date.
    Usage: GET /api/labs/slots/available/?service_id=1&date=2025-10-28
    """
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('service_id', openapi.IN_QUERY, description="ID of the test service.", type=openapi.TYPE_INTEGER, required=True),
            openapi.Parameter('date', openapi.IN_QUERY, description="Date to check for slots (YYYY-MM-DD).", type=openapi.TYPE_STRING, required=True),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        service_id = self.request.query_params.get('service_id')
        date_str = self.request.query_params.get('date')
        if not service_id or not date_str:
            return TimeSlot.objects.none()
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            return TimeSlot.objects.filter(
                test_service_id=service_id, 
                date=date, 
                is_booked=False
            )
        except (ValueError, TypeError):
            return TimeSlot.objects.none()

# <<< THIS VIEW IS HEAVILY MODIFIED
class BookingCreateView(generics.CreateAPIView):
    """
    Create a new booking. Automatically applies the best active offer.
    """
    serializer_class = BookingCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        slot = serializer.validated_data['slot']
        test_service = serializer.validated_data['test_service']
        original_price = test_service.price
        
        # --- AUTOMATIC OFFER APPLICATION LOGIC ---
        applied_offer = None
        discount_amount = Decimal('0.00')

        # Find the best valid offer for this test service
        now = timezone.now()
        best_offer = LabTestOffer.objects.filter(
            applicable_tests=test_service,
            is_active=True,
            valid_from__lte=now,
            valid_to__gte=now
        ).order_by('-discount_value').first()

        if best_offer:
            applied_offer = best_offer
            discount_amount = best_offer.calculate_discount(original_price)

        final_price = original_price - discount_amount
        # --- END OFFER LOGIC ---

        with transaction.atomic():
            locked_slot = TimeSlot.objects.select_for_update().get(pk=slot.pk)
            if locked_slot.is_booked:
                return Response({"detail": "This time slot has already been booked."}, status=status.HTTP_400_BAD_REQUEST)
            
            locked_slot.is_booked = True
            locked_slot.save()
            
            # Save booking with price and offer details
            booking = serializer.save(
                customer=self.request.user,
                original_price=original_price,
                applied_offer=applied_offer,
                discount_amount=discount_amount,
                final_price=final_price
            )

        # Placeholder for notification
        print(f"Booking confirmation for {booking.id} would be sent here.")
        
        headers = self.get_success_headers(serializer.data)
        # Return the full booking details, not just the input
        response_serializer = LabBookingSerializer(booking)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

class UserBookingListView(generics.ListAPIView):
    """List all bookings for the currently logged-in user."""
    serializer_class = LabBookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return LabBooking.objects.filter(customer=self.request.user).order_by('-created_at')

class UserBookingDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update (cancel only), or delete a specific booking for the logged-in user."""
    queryset = LabBooking.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsBookingOwner]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserBookingUpdateSerializer
        return LabBookingSerializer

    def perform_destroy(self, instance):
        slot = instance.slot
        slot.is_booked = False
        slot.save()
        instance.delete()

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.status == LabBooking.BookingStatus.CANCELLED:
            slot = instance.slot
            slot.is_booked = False
            slot.save()

# --- NEW CUSTOMER VIEW FOR OFFERS ---
class ActiveOffersListView(generics.ListAPIView):
    """Lists all currently active and valid offers."""
    serializer_class = LabTestOfferSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        now = timezone.now()
        return LabTestOffer.objects.filter(is_active=True, valid_from__lte=now, valid_to__gte=now)

# --- ADMIN FACING VIEWS ---

# <<< NEW ADMIN VIEW FOR OFFERS
class LabTestOfferAdminViewSet(viewsets.ModelViewSet):
    """Admin endpoint for managing lab test offers."""
    queryset = LabTestOffer.objects.all()
    serializer_class = LabTestOfferSerializer
    permission_classes = [permissions.IsAdminUser]

class TestServiceAdminViewSet(viewsets.ModelViewSet):
    """Admin endpoint for managing test services."""
    queryset = TestService.objects.all()
    serializer_class = TestServiceSerializer
    permission_classes = [permissions.IsAdminUser]

class TimeSlotAdminViewSet(viewsets.ModelViewSet):
    """Admin endpoint for managing time slots."""
    queryset = TimeSlot.objects.all()
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAdminUser]

class AllBookingsAdminView(generics.ListAPIView):
    """Admin endpoint to view all bookings."""
    queryset = LabBooking.objects.all().order_by('-created_at')
    serializer_class = LabBookingSerializer
    permission_classes = [permissions.IsAdminUser]

# <<< NEW VIEW FOR THE HOME PAGE
class FeaturedTestServiceListView(generics.ListAPIView):
    """
    Returns a paginated list of active and featured lab tests,
    including any active offer and the final calculated price.
    """
    queryset = TestService.objects.filter(is_active=True, is_featured=True)
    serializer_class = FeaturedTestServiceSerializer
    permission_classes = [permissions.AllowAny] # Allow anyone to see featured tests    