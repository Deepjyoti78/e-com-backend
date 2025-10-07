# accounts/validators.py
from django.core.exceptions import ValidationError

def validate_latitude(value):
    """Checks if the latitude value is between -90 and 90."""
    if not -90 <= value <= 90:
        raise ValidationError('Latitude must be between -90 and 90.')

def validate_longitude(value):
    """Checks if the longitude value is between -180 and 180."""
    if not -180 <= value <= 180:
        raise ValidationError('Longitude must be between -180 and 180.')