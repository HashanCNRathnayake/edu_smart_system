from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Student
from .serializers import StudentSerializer


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "student_number",
        "first_name",
        "last_name",
        "email",
        "phone",
    ]

    ordering_fields = [
        "student_number",
        "first_name",
        "last_name",
        "created_at",
    ]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)