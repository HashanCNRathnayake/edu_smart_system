from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from apps.students.models import Student
from apps.teachers.models import Teacher
from .models import Course, Batch


class AcademicTests(APITestCase):
    def test_enrolment_and_duplicate(self):
        user = get_user_model().objects.create_superuser(username='academic_admin', password='test-only')
        self.client.force_authenticate(user)
        course = Course.objects.create(code='TEST', name='Test course')
        teacher = Teacher.objects.create(first_name='Test', last_name='Teacher')
        student = Student.objects.create(student_number='TEST-1', first_name='Test', last_name='Student')
        batch = Batch.objects.create(code='TEST-B', course=course, teacher=teacher, start_date='2026-01-01', end_date='2026-02-01')
        payload = {'batch': batch.pk, 'student': str(student.pk), 'status': 'active'}
        self.assertEqual(self.client.post('/api/v1/enrolments/', payload).status_code, 201)
        self.assertEqual(self.client.post('/api/v1/enrolments/', payload).status_code, 400)

    def test_permissions(self):
        self.client.force_authenticate(get_user_model().objects.create_user(username='ordinary'))
        self.assertEqual(self.client.get('/api/v1/courses/').status_code, 403)
