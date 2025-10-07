from django.db import models
from django.conf import settings
from config.base import TimeStampModel
from django.utils import timezone
from decimal import Decimal
from django.core.validators import MinValueValidator

class TestService(TimeStampModel):
    class ServiceType(models.TextChoices):
        LAB_TEST = 'LAB_TEST', 'Lab Test'
        ECG = 'ECG', 'ECG'

    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    service_type = models.CharField(max_length=10, choices=ServiceType.choices)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.get_service_type_display()})"

class TimeSlot(TimeStampModel):
    test_service = models.ForeignKey(TestService, on_delete=models.CASCADE, related_name='slots')
    date = models.DateField()
    start_time = models.TimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('test_service', 'date', 'start_time')
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"{self.test_service.name} on {self.date} at {self.start_time.strftime('%I:%M %p')}"

class LabTestOffer(TimeStampModel):
    class DiscountType(models.TextChoices):
        PERCENTAGE = 'PERCENTAGE', 'Percentage'
        FLAT = 'FLAT', 'Flat'

    offer_name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    discount_value = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    applicable_tests = models.ManyToManyField(TestService, related_name='offers')
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.offer_name

    def is_valid(self):
        """Checks if the offer is active and within its validity period."""
        now = timezone.now()
        return self.is_active and self.valid_from <= now <= self.valid_to

    def calculate_discount(self, original_price):
        """Calculates the discount for a given price."""
        original_price = Decimal(original_price)
        if self.discount_type == self.DiscountType.PERCENTAGE:
            discount = (original_price * self.discount_value / Decimal('100')).quantize(Decimal('0.01'))
            return min(original_price, discount)
        else: # FLAT
            return min(original_price, self.discount_value)

class LabBooking(TimeStampModel):
    class BookingStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        COMPLETED = 'COMPLETED', 'Completed'

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    test_service = models.ForeignKey(TestService, on_delete=models.CASCADE, related_name='bookings')
    slot = models.OneToOneField(TimeSlot, on_delete=models.CASCADE, related_name='booking')
    status = models.CharField(max_length=10, choices=BookingStatus.choices, default=BookingStatus.PENDING)
    
    original_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    applied_offer = models.ForeignKey(
        LabTestOffer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"Booking {self.id} for {self.customer.mobile} - {self.test_service.name}"