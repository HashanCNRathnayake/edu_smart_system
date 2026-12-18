from datetime import date, timedelta
from rest_framework.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from apps.courses.views import AcademicViewSet
from .models import Classroom, ScheduledClass
from .serializers import ClassroomSerializer, ScheduledClassSerializer


class ClassroomViewSet(AcademicViewSet):
    queryset = Classroom.objects.order_by('name')
    serializer_class = ClassroomSerializer
    search_fields = ['name']


class ScheduledClassViewSet(AcademicViewSet):
    queryset = ScheduledClass.objects.select_related('batch', 'teacher', 'classroom').order_by('date', 'start_time', 'pk')
    serializer_class = ScheduledClassSerializer
    search_fields = ['batch__code', 'teacher__first_name', 'teacher__last_name', 'classroom__name']

    def get_queryset(self):
        rows = super().get_queryset()
        week = self.request.query_params.get('week')
        if week:
            try:
                start = date.fromisoformat(week)
                rows = rows.filter(date__range=(start, start + timedelta(days=6)))
            except (ValueError, OverflowError) as exc:
                raise ValidationError('Invalid week start date.') from exc
        if self.request.query_params.get('upcoming') == '1':
            now = timezone.localtime() if timezone.is_aware(timezone.now()) else timezone.now()
            rows = rows.filter(status='scheduled').filter(Q(date__gt=now.date()) | Q(date=now.date(), start_time__gte=now.time()))
        return rows
