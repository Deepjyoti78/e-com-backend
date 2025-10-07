# in delivery/models.py

from django.db import models
from django.conf import settings

class DeliveryProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='delivery_profile'
    )
    phone_number = models.CharField(max_length=15, unique=True, blank=True, null=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # <<< THIS METHOD HAS BEEN UPDATED
    def __str__(self):
        # We use user.id because your custom User model does not have a 'username' field.
        # Every user will always have an ID.
        return f"Delivery profile for user ID: {self.user.id}"