from rest_framework import serializers
from labs.models import TestService, TimeSlot, LabBooking, LabTestOffer
from accounts.api.serializers import ProfileSerializer
from django.utils import timezone
from decimal import Decimal

class TestServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestService
        fields = ['id', 'name', 'description', 'price', 'service_type']

class TimeSlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeSlot
        fields = ['id', 'date', 'start_time']


# <<< NEW SERIALIZER FOR DISPLAYING OFFER DETAILS
class OfferDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabTestOffer
        fields = ['offer_name', 'description', 'discount_type', 'discount_value']

# <<< NEW SERIALIZER FOR THE FEATURED ENDPOINT
class FeaturedTestServiceSerializer(serializers.ModelSerializer):
    offer = serializers.SerializerMethodField()
    final_price = serializers.SerializerMethodField()

    class Meta:
        model = TestService
        fields = [
            'id', 'name', 'description', 
            'price', 'offer', 'final_price'
        ]

    def get_offer(self, obj):
        now = timezone.now()
        best_offer = obj.offers.filter(
            is_active=True,
            valid_from__lte=now,
            valid_to__gte=now
        ).order_by('-discount_value').first()
        
        if best_offer:
            return OfferDetailSerializer(best_offer).data
        return None

    def get_final_price(self, obj):
        offer_data = self.get_offer(obj)
        original_price = obj.price

        if not offer_data:
            return original_price

        discount_type = offer_data['discount_type']
        discount_value = Decimal(offer_data['discount_value'])

        if discount_type == LabTestOffer.DiscountType.PERCENTAGE:
            discount_amount = (original_price * discount_value / Decimal('100'))
        else: # FLAT
            discount_amount = discount_value
        
        # Ensure discount doesn't make price negative
        final_price = max(Decimal('0.00'), original_price - discount_amount)
        return final_price.quantize(Decimal('0.01'))


class LabTestOfferSerializer(serializers.ModelSerializer):
    """Serializer for viewing lab test offers."""
    class Meta:
        model = LabTestOffer
        fields = [
            'id', 'offer_name', 'description', 'discount_type', 
            'discount_value', 'applicable_tests', 'valid_from', 'valid_to'
        ]

class LabBookingSerializer(serializers.ModelSerializer):
    """Updated serializer to show offer details in a booking."""
    test_service = TestServiceSerializer(read_only=True)
    slot = TimeSlotSerializer(read_only=True)
    customer = ProfileSerializer(read_only=True)
    applied_offer = LabTestOfferSerializer(read_only=True)

    class Meta:
        model = LabBooking
        fields = [
            'id', 'customer', 'test_service', 'slot', 'status', 'created_at',
            'original_price', 'applied_offer', 'discount_amount', 'final_price'
        ]

class BookingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabBooking
        fields = ['test_service', 'slot']

class UserBookingUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabBooking
        fields = ['status']

    def validate_status(self, value):
        if value != LabBooking.BookingStatus.CANCELLED:
            raise serializers.ValidationError("You can only update the status to CANCELLED.")
        return value