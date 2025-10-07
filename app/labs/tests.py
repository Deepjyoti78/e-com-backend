from django.test import TestCase

# Create your tests here.
# labs/tests.py
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import TestService, TimeSlot, LabBooking
from accounts.models import User
from datetime import date, time
from .models import LabTestOffer
from datetime import timedelta
from decimal import Decimal
from django.utils import timezone


class LabBookingAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(mobile='1112223333', password='password123')
        self.other_user = User.objects.create_user(mobile='4445556666', password='password123')
        self.test_service = TestService.objects.create(name='Blood Test', description='Test', price=50.00, service_type='LAB_TEST')
        self.slot1 = TimeSlot.objects.create(test_service=self.test_service, date=date(2025, 11, 1), start_time=time(9, 0))
        self.slot2 = TimeSlot.objects.create(test_service=self.test_service, date=date(2025, 11, 1), start_time=time(10, 0), is_booked=True)
        self.client.force_authenticate(user=self.user)

    def test_list_services(self):
        url = reverse('service-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_list_available_slots(self):
        url = reverse('available-slots') + f'?service_id={self.test_service.id}&date=2025-11-01'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], self.slot1.id)

    def test_create_booking_success(self):
        url = reverse('booking-create')
        data = {'test_service': self.test_service.id, 'slot': self.slot1.id}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.slot1.refresh_from_db()
        self.assertTrue(self.slot1.is_booked)

    def test_create_booking_for_booked_slot(self):
        url = reverse('booking-create')
        data = {'test_service': self.test_service.id, 'slot': self.slot2.id}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # self.assertIn('already been booked', response.data[0])
        self.assertIn('already been booked', response.data.get('detail', ''))


    def test_user_can_view_own_bookings(self):
        LabBooking.objects.create(customer=self.user, test_service=self.test_service, slot=self.slot2)
        url = reverse('user-booking-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_user_cannot_view_other_users_booking(self):
        booking = LabBooking.objects.create(customer=self.other_user, test_service=self.test_service, slot=self.slot2)
        url = reverse('user-booking-detail', kwargs={'pk': booking.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

class LabOfferAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(mobile='5555555555', password='password123')
        self.admin_user = User.objects.create_superuser(mobile='9999999999', password='password123')
        self.service1 = TestService.objects.create(name='ECG', description='ECG Test', price=1000.00, service_type='ECG')
        self.service2 = TestService.objects.create(name='Sugar Test', description='Test', price=500.00, service_type='LAB_TEST')
        
        self.slot = TimeSlot.objects.create(test_service=self.service1, date=date.today() + timedelta(days=1), start_time=time(11,0))

        now = timezone.now()
        self.offer = LabTestOffer.objects.create(
            offer_name="Heart Health 20% Off", discount_type='PERCENTAGE', discount_value=20.00,
            valid_from=now - timedelta(days=1), valid_to=now + timedelta(days=1)
        )
        self.offer.applicable_tests.add(self.service1)

    def test_booking_with_automatic_offer(self):
        """Test that booking a test with an active offer applies the discount."""
        self.client.force_authenticate(user=self.user)
        url = reverse('booking-create')
        data = {'test_service': self.service1.id, 'slot': self.slot.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['original_price']), self.service1.price)
        self.assertEqual(Decimal(response.data['discount_amount']), 200.00) # 20% of 1000
        self.assertEqual(Decimal(response.data['final_price']), 800.00)
        self.assertEqual(response.data['applied_offer']['id'], self.offer.id)

    def test_booking_without_offer(self):
        """Test that booking a test without an offer has no discount."""
        # Create a slot for the service that has no offer
        slot2 = TimeSlot.objects.create(test_service=self.service2, date=date.today() + timedelta(days=1), start_time=time(12,0))
        self.client.force_authenticate(user=self.user)
        url = reverse('booking-create')
        data = {'test_service': self.service2.id, 'slot': slot2.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(response.data['original_price']), self.service2.price)
        self.assertEqual(Decimal(response.data['discount_amount']), 0.00)
        self.assertEqual(Decimal(response.data['final_price']), self.service2.price)
        self.assertIsNone(response.data['applied_offer'])        