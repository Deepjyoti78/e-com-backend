from django.contrib import admin
from .models import DeliveryProfile

# This line tells the Django admin to display the DeliveryProfile model
admin.site.register(DeliveryProfile)