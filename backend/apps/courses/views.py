from django.db import IntegrityError, transaction
from rest_framework import filters, permissions, viewsets
from rest_framework.exceptions import ValidationError
from apps.students.views import StudentPagination
from .models import Course, Batch, Enrolment
from .serializers import CourseSerializer, BatchSerializer, EnrolmentSerializer


class AcademicPermissions(permissions.DjangoModelPermissions):
    # DRF does not require view permission for GET by default.
    perms_map = {**permissions.DjangoModelPermissions.perms_map, 'GET': ['%(app_label)s.view_%(model_name)s'], 'HEAD': ['%(app_label)s.view_%(model_name)s']}


class AcademicViewSet(viewsets.ModelViewSet):
    permission_classes = [AcademicPermissions]
    pagination_class = StudentPagination
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    filter_backends = [filters.SearchFilter]

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get('status')
        return queryset.filter(status=status) if status else queryset

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as exc:
            raise ValidationError('A conflicting record already exists.') from exc


class CourseViewSet(AcademicViewSet):
    queryset = Course.objects.order_by('code')
    serializer_class = CourseSerializer
    search_fields = ['code', 'name']


class BatchViewSet(AcademicViewSet):
    queryset = Batch.objects.select_related('course', 'teacher').order_by('code')
    serializer_class = BatchSerializer
    search_fields = ['code', 'course__name', 'teacher__first_name', 'teacher__last_name']


class EnrolmentViewSet(AcademicViewSet):
    queryset = Enrolment.objects.select_related('student', 'batch', 'batch__course').order_by('pk')
    serializer_class = EnrolmentSerializer
    search_fields = ['student__student_number', 'student__first_name', 'student__last_name', 'batch__code']
