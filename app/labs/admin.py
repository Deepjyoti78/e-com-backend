# in labs/admin.py

from django.contrib import admin
from .models import TestService, TimeSlot, LabBooking , LabTestOffer

# These lines tell the Django admin to display the new models
admin.site.register(TestService)
admin.site.register(TimeSlot)
admin.site.register(LabBooking)
admin.site.register(LabTestOffer)