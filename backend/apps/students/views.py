from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination

from .models import Student
from .permissions import StudentPermissions
from .serializers import StudentSerializer


class StudentPagination(PageNumberPagination):
    page_size = 10


class StudentViewSet(viewsets.ModelViewSet):
    """Permission-protected student directory with server-side filtering."""

    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [StudentPermissions]
    pagination_class = StudentPagination
    # Preserve historical records by allowing status changes, not API deletion.
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['student_number', 'first_name', 'last_name', 'email', 'phone']
    ordering_fields = ['student_number', 'first_name', 'last_name', 'created_at']
    ordering = ['student_number']

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get('status')
        if status:
            if status not in Student.Status.values:
                raise ValidationError({'status': 'Invalid student status.'})
            queryset = queryset.filter(status=status)
        return queryset

    def perform_create(self, serializer):
        # Never trust a client-supplied creator identity.
        serializer.save(created_by=self.request.user)
