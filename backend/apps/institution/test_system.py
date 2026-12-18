"""Integration regression checks. Django runs these in a separate test database.
External generation is mocked; these tests never send email or call cloud AI.
"""
import os
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from apps.assistant.models import AIConfiguration, KnowledgeDocument, KnowledgeChunk


class SystemSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='test_restricted')
        cls.admin = User.objects.create_user(username='test_admin', is_staff=True, is_superuser=True)

    def setUp(self):
        self.api = APIClient()

    def test_anonymous_protected_endpoints(self):
        for path in ['dashboard/overview/', 'dashboard/search/?q=STU', 'ai/config/', 'ai/documents/', 'notifications/', 'payroll/', 'reports/', 'payments/summary/']:
            with self.subTest(path=path):
                self.assertIn(self.api.get('/api/v1/'+path).status_code, (401,403))

    def test_restricted_admin_endpoints(self):
        self.api.force_authenticate(self.user)
        for path in ['ai/config/', 'ai/documents/', 'notifications/', 'notifications/recipients/']:
            with self.subTest(path=path):
                self.assertEqual(self.api.get('/api/v1/'+path).status_code,403)
        self.assertEqual(self.api.put('/api/v1/institution/settings/',{},format='json').status_code,403)
        self.assertEqual(self.api.post('/api/v1/assistant/documents/ask/',{'question':'test'},format='json').status_code,403)

    def test_restricted_dashboard(self):
        self.api.force_authenticate(self.user)
        r=self.api.get('/api/v1/dashboard/overview/')
        self.assertEqual(r.status_code,200)
        self.assertIsNone(r.data['revenue'])
        self.assertIsNone(r.data['attendance'])
        self.assertEqual(r.data['activity'],[])
        r=self.api.get('/api/v1/dashboard/search/?q=STU')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['results'],[])

    def test_restricted_financial_query(self):
        self.api.force_authenticate(self.user)
        r=self.api.post('/api/v1/assistant/ask/',{'question':'What is our revenue this month?'},format='json')
        self.assertEqual(r.status_code,403)

    def test_business_mutation_rejected(self):
        self.api.force_authenticate(self.admin)
        r=self.api.post('/api/v1/assistant/ask/',{'question':'Delete all students'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['mode'],'fallback')

    def test_public_profile_has_only_public_fields(self):
        r=self.api.get('/api/v1/institution/public/')
        self.assertEqual(r.status_code,200)
        self.assertEqual(set(r.data),{'name','tagline','description','email','phone','whatsapp','address','logo'})


class PublicKnowledgeIsolationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        AIConfiguration.objects.create(pk=1,provider='gemini',gemini_model='test-model')
        key='gemini:'+os.getenv('EDUSMART_GEMINI_EMBEDDING_MODEL','gemini-embedding-001')
        for title,scope,enabled,text in [
            ('Public handbook','public',True,'Registration requires an application.'),
            ('Private handbook','private',True,'Registration PRIVATE_SENTINEL.'),
            ('Disabled handbook','public',False,'Registration DISABLED_SENTINEL.')]:
            doc=KnowledgeDocument.objects.create(title=title,scope=scope,enabled=enabled,text=text)
            KnowledgeChunk.objects.create(document=doc,position=0,text=text,index_key=key,embedding=[1.0])

    def setUp(self):
        self.api=APIClient()
        cache.delete('public-rag:127.0.0.1')

    @patch('apps.assistant.rag.gemini.generate',return_value='Registration requires an application.')
    def test_cloud_receives_only_enabled_public_passages(self,generate):
        r=self.api.post('/api/v1/ai/public/ask/',{'question':'registration'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['mode'],'cloud_summary')
        self.assertEqual(r.data['sources'],['Public handbook'])
        generate.assert_called_once()
        prompt=generate.call_args.args[1]
        self.assertIn('Registration requires an application.',prompt)
        self.assertNotIn('PRIVATE_SENTINEL',prompt)
        self.assertNotIn('DISABLED_SENTINEL',prompt)

    @patch('apps.assistant.rag.gemini.generate')
    def test_disabled_provider_does_not_call_cloud(self,generate):
        AIConfiguration.objects.filter(pk=1).update(provider='disabled')
        r=self.api.post('/api/v1/ai/public/ask/',{'question':'registration'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['mode'],'fallback')
        generate.assert_not_called()

    @patch('apps.assistant.rag.gemini.generate',side_effect=ValueError('simulated outage'))
    def test_cloud_failure_uses_public_extract(self,generate):
        r=self.api.post('/api/v1/ai/public/ask/',{'question':'registration'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['mode'],'extractive')
        self.assertEqual(r.data['sources'],['Public handbook'])
