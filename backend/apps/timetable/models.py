from django.db import models


class Classroom(models.Model):
    name = models.CharField(max_length=100, unique=True)
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')

    def __str__(self):
        return self.name


class ScheduledClass(models.Model):
    batch = models.ForeignKey('courses.Batch', on_delete=models.PROTECT)
    teacher = models.ForeignKey('teachers.Teacher', on_delete=models.PROTECT)
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT)
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=10, choices=[('scheduled', 'Scheduled'), ('cancelled', 'Cancelled')], default='scheduled')

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(end_time__gt=models.F('start_time')), name='class_valid_times')]
