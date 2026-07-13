from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
import uuid
import os


def verification_upload_path(instance, filename):
    """Store verification docs under a random, non-guessable filename so
    they can't be enumerated even if someone finds the media URL prefix.
    """
    ext = os.path.splitext(filename)[1].lower()
    return f"verification/{instance.user_id}/{uuid.uuid4().hex}{ext}"

class Profile(models.Model):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('landlord', 'Landlord'),
    ]

    ACADEMIC_LEVEL_CHOICES = [
        ('undergraduate', 'Undergraduate'),
        ('masters', 'Masters'),
        ('phd', 'PhD'),
        ('other', 'Other'),
    ]

    VERIFICATION_STATUS_CHOICES = [
        ('unsubmitted', 'Not Submitted'),
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    academic_level = models.CharField(
        max_length=50,
        choices=ACADEMIC_LEVEL_CHOICES,
        blank=True,
        null=True
    )
    desired_price_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    desired_price_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    desired_location = models.CharField(max_length=255, blank=True, null=True)
    distance_from_campus = models.IntegerField(null=True, blank=True)
    contact_number = models.CharField(max_length=50, blank=True, null=True)

    # Verification fields
    # NOTE: these were ImageField, which silently rejects valid PDF uploads
    # even though the upload form and content-type check both allow PDFs.
    # FileField + an explicit extension validator fixes that while still
    # restricting the allowed types.
    national_id = models.FileField(
        upload_to=verification_upload_path,
        blank=True, null=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'])],
    )
    water_bill = models.FileField(
        upload_to=verification_upload_path,
        blank=True, null=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'])],
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS_CHOICES,
        default='unsubmitted',
    )
    verification_note = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    def is_verified(self):
        return self.verification_status == 'verified'

    def can_list_property(self):
        return self.role == 'landlord' and self.verification_status == 'verified'
