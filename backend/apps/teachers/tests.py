from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Teacher


class TeacherTests(APITestCase):
    def test_create_and_filter(self):
        admin = get_user_model().objects.create_superuser(username='admin_test', password='test-only-password')
        self.client.force_authenticate(admin)
        response = self.client.post('/api/v1/teachers/', {'first_name':'Test', 'last_name':'Teacher'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data['teacher_number'].startswith('TCH-'))
        self.assertEqual(Teacher.objects.count(), 1)
        self.assertEqual(self.client.get('/api/v1/teachers/?status=active').data['count'], 1)
        self.assertEqual(self.client.delete(f"/api/v1/teachers/{response.data['id']}/").status_code, 405)

    def test_unprivileged_access(self):
        user = get_user_model().objects.create_user(username='ordinary_test')
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get('/api/v1/teachers/').status_code, 403)
