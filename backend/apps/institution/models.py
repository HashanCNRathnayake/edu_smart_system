from django.db import models


class InstitutionProfile(models.Model):
    """Single institution's explicitly public branding and contact details."""
    name = models.CharField(max_length=150, blank=True)
    tagline = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True, max_length=4000)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True, max_length=1000)
    logo = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
