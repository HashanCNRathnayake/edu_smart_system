from django.db import models


class Status(models.TextChoices):
    ACTIVE = 'active', 'Active'
    INACTIVE = 'inactive', 'Inactive'


class Course(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    duration_weeks = models.PositiveIntegerField(default=1)
    fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    def __str__(self):
        return f'{self.code} - {self.name}'


class Batch(models.Model):
    course = models.ForeignKey(Course, on_delete=models.PROTECT)
    code = models.CharField(max_length=30, unique=True)
    teacher = models.ForeignKey('teachers.Teacher', on_delete=models.PROTECT)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    def __str__(self):
        return self.code


class Enrolment(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT)
    student = models.ForeignKey('students.Student', on_delete=models.PROTECT)
    enrolled_on = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        # Database constraint also protects against simultaneous duplicate requests.
        constraints = [models.UniqueConstraint(fields=['batch', 'student'], name='unique_batch_student')]
