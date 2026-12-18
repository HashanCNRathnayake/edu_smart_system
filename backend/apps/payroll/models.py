from django.conf import settings
from django.db import models


class SalaryRate(models.Model):
    teacher = models.OneToOneField('teachers.Teacher', on_delete=models.PROTECT)
    method = models.CharField(max_length=12, choices=[('monthly','Monthly'),('hourly','Hourly'),('class','Per class')])
    rate = models.DecimalField(max_digits=12, decimal_places=2)


class Payroll(models.Model):
    # Snapshot the approved inputs so future rate changes do not rewrite history.
    teacher = models.ForeignKey('teachers.Teacher', on_delete=models.PROTECT)
    month = models.DateField()
    method = models.CharField(max_length=12)
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    units = models.DecimalField(max_digits=8, decimal_places=2)
    allowance = models.DecimalField(max_digits=12, decimal_places=2)
    institute_method = models.CharField(max_length=12, default='none', choices=[('none','None'),('fixed','Fixed'),('percent','Percentage'),('student','Per student')])
    institute_rate = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    student_count = models.PositiveIntegerField(default=0)
    institute_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance = models.ForeignKey("SalaryAdvance", null=True, blank=True, on_delete=models.PROTECT)
    advance_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_reference = models.CharField(max_length=120, blank=True)
    other_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    other_reason = models.CharField(max_length=250, blank=True)
    deduction = models.DecimalField(max_digits=12, decimal_places=2)
    net = models.DecimalField(max_digits=16, decimal_places=2)
    status = models.CharField(max_length=10, default='pending', choices=[('pending','Pending'),('approved','Approved'),('paid','Paid')])
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='payroll_created')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name='payroll_approved')
    paid_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name='payroll_paid')
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True)
    paid_at = models.DateTimeField(null=True)
    reference = models.CharField(max_length=120, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['teacher','month'], name='unique_teacher_payroll_month'), models.CheckConstraint(condition=models.Q(net__gte=0), name='payroll_nonnegative_net')]


class SalaryAdvance(models.Model):
    # Records money already issued outside EduSmart; never initiates a transfer.
    teacher = models.ForeignKey('teachers.Teacher', on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=120, unique=True)
    issued_on = models.DateField()
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name='salary_advance_positive')]
