from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token


class SettingsAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='retail_tester', email='retail@example.com', password='StrongPassword21!'
        )
        self.token = Token.objects.create(user=self.user)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {self.token.key}'

    def test_profile_persists_and_rejects_duplicate_email(self):
        response = self.client.put('/api/user/profile/', {
            'first_name': 'Retail', 'last_name': 'Analyst',
            'email': 'New@Example.com', 'professional_role': 'Analyst',
            'department': 'Operations',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200, response.content)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'new@example.com')
        self.assertEqual(self.client.get('/api/user/profile/').json()['full_name'], 'Retail Analyst')
        other = get_user_model().objects.create_user(username='other', email='taken@example.com')
        self.assertEqual(other.email, 'taken@example.com')
        duplicate = self.client.put('/api/user/profile/', {'email': 'TAKEN@example.com'}, content_type='application/json')
        self.assertEqual(duplicate.status_code, 400)

    def test_notification_preference_is_saved(self):
        result = self.client.put('/api/user/notifications/', {
            'model_performance_alerts': False, 'data_validation_reports': True,
        }, content_type='application/json')
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(self.client.get('/api/user/notifications/').json(), {
            'model_performance_alerts': False, 'data_validation_reports': True,
        })

    def test_api_key_authentication_and_rotation(self):
        first_key = self.user.api_key
        self.client.defaults.pop('HTTP_AUTHORIZATION')
        self.client.defaults['HTTP_X_API_KEY'] = first_key
        self.assertEqual(self.client.get('/api/user/profile/').status_code, 200)
        rotated = self.client.post('/api/user/generate-api-key/')
        self.assertEqual(rotated.status_code, 200)
        self.assertNotEqual(rotated.json()['api_key'], first_key)
        self.client.defaults['HTTP_X_API_KEY'] = first_key
        self.assertEqual(self.client.get('/api/user/profile/').status_code, 401)
        self.client.defaults['HTTP_X_API_KEY'] = rotated.json()['api_key']
        self.assertEqual(self.client.get('/api/user/profile/').status_code, 200)

    def test_logout_revokes_token(self):
        self.assertEqual(self.client.post('/api/auth/logout/').status_code, 200)
        self.assertEqual(self.client.get('/api/user/profile/').status_code, 401)
