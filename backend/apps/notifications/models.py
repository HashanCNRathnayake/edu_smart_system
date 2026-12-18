from django.conf import settings
from django.db import models


class Notification(models.Model):
    """One reviewed message per recipient; delivery attempts are never auto-retried."""
    kind = models.CharField(max_length=30)
    recipient_type = models.CharField(max_length=12)
    recipient_id = models.CharField(max_length=40)
    recipient_name = models.CharField(max_length=210)
    destination = models.CharField(max_length=254)
    channel = models.CharField(max_length=12)
    subject = models.CharField(max_length=160)
    body = models.TextField()
    status = models.CharField(max_length=16, default='draft', choices=[(s,s) for s in ('draft','approved','sending','sent','failed','prepared','cancelled')])
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='notifications_created')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name='notifications_approved')
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True)
    attempted_at = models.DateTimeField(null=True)
    sent_at = models.DateTimeField(null=True)
