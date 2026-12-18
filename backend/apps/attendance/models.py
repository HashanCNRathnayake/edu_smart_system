from django.conf import settings
from django.db import models


class Attendance(models.Model):
    """One attendance decision per student and scheduled class."""
    class Status(models.TextChoices):
        PRESENT = 'present', 'Present'
        ABSENT = 'absent', 'Absent'
        LATE = 'late', 'Late'
        EXCUSED = 'excused', 'Excused'

    scheduled_class = models.ForeignKey('timetable.ScheduledClass', on_delete=models.PROTECT)
    student = models.ForeignKey('students.Student', on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices)
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['scheduled_class', 'student'], name='unique_class_attendance')]
