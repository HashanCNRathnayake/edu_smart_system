from django.conf import settings
from django.db import models
from django.db.models import Q

class Invoice(models.Model):
    enrolment = models.OneToOneField('courses.Enrolment', on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    issued_at = models.DateTimeField(auto_now_add=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name='invoice_positive_amount')]

class Payment(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=[('cash','Cash'),('bank','Bank transfer'),('other','Other')])
    reference = models.CharField(max_length=120, blank=True)
    request_id = models.UUIDField(unique=True)
    recorded_at = models.DateTimeField(auto_now_add=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name='payment_positive_amount')]
