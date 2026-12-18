from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Student


class StudentApiTests(APITestCase):
    """Exercise real API permissions and persistence in an isolated test database."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='student_test_staff')
        self.user.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='students',
            codename__in=['view_student', 'add_student', 'change_student'],
        ))
        self.url = reverse('student-list')
        self.client.force_authenticate(self.user)

    def test_create_search_and_deactivate(self):
        response = self.client.post(self.url, {'first_name': 'Test', 'last_name': 'Learner'})
        self.assertEqual(response.status_code, 201)
        student = Student.objects.get(pk=response.data['id'])
        self.assertTrue(student.student_number.startswith('STU-'))
        self.assertEqual(student.created_by, self.user)
        detail = reverse('student-detail', args=[student.pk])
        response = self.client.patch(detail, {'status': 'inactive', 'student_number': 'changed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['student_number'], student.student_number)
        self.assertEqual(self.client.get(self.url, {'status': 'inactive', 'search': 'Learner'}).data['count'], 1)
        self.assertEqual(self.client.delete(detail).status_code, 405)

    def test_future_birth_date_rejected(self):
        response = self.client.post(self.url, {'first_name': 'Test', 'last_name': 'Learner', 'date_of_birth': '2999-01-01'})
        self.assertEqual(response.status_code, 400)

    def test_unprivileged_user_denied(self):
        user = get_user_model().objects.create_user(username='student_test_teacher')
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {'first_name': 'Test', 'last_name': 'Learner'}).status_code, 403)
