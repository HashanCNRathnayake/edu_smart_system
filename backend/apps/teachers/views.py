from django.contrib.auth import get_user_model
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.students.permissions import StudentPermissions
from apps.students.views import StudentPagination
from .models import Teacher
from .serializers import TeacherSerializer


class TeacherViewSet(viewsets.ModelViewSet):
    queryset = Teacher.objects.all().order_by('pk')
    serializer_class = TeacherSerializer
    permission_classes = [StudentPermissions]
    pagination_class = StudentPagination
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']
    filter_backends = [filters.SearchFilter]
    search_fields = ['first_name', 'last_name', 'email', 'phone']

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get('status')
        if status:
            if status not in Teacher.Status.values:
                raise ValidationError({'status': 'Invalid status.'})
            queryset = queryset.filter(status=status)
        return queryset

    def filter_queryset(self, queryset):
        search = self.request.query_params.get('search', '').strip()
        if search.upper().startswith('TCH-') and search[4:].isdigit():
            return queryset.filter(pk=int(search[4:]))
        return super().filter_queryset(queryset)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=['get'], url_path='accounts')
    def accounts(self, request):
        users = get_user_model().objects.filter(groups__name='Teacher', is_superuser=False).distinct().order_by('username')
        return Response(list(users.values('id', 'username')))
