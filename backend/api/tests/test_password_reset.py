from datetime import timedelta
from html import unescape
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='retail-user',
            email='retail@example.test',
            password='OriginalPass21!',
        )
        self.original_token = Token.objects.create(user=self.user)

    @patch.dict('os.environ', {
        'BREVO_EMAIL': 'sender@example.test',
        'BREVO_API_KEY': 'mock-api-key',
        'FRONTEND_URL': 'https://frontend.example.test',
    })
    @patch('api.views.requests.post')
    def test_reset_requires_emailed_link_and_cannot_be_replayed(self, send_email):
        send_email.return_value = Mock(status_code=201)
        send_email.return_value.raise_for_status.return_value = None

        response = self.client.post('/api/auth/reset-password/', {
            'email': self.user.email,
            'password': 'NewSecurePass21!',
        })
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OriginalPass21!'))

        response = self.client.post('/api/auth/forgot-password/', {'email': self.user.email})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(send_email.call_count, 1)
        message = send_email.call_args.kwargs['json']
        link = unescape(message['htmlContent'].split('href="', 1)[1].split('"', 1)[0])
        self.assertEqual(urlsplit(link).netloc, 'frontend.example.test')
        values = parse_qs(urlsplit(link).query)
        payload = {
            'uid': values['uid'][0],
            'token': values['token'][0],
            'password': 'NewSecurePass21!',
        }

        response = self.client.post('/api/auth/reset-password/', payload)
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass21!'))
        self.assertFalse(Token.objects.filter(pk=self.original_token.pk).exists())
        self.assertEqual(self.client.post('/api/auth/reset-password/', payload).status_code, 400)

        response = self.client.post('/api/auth/forgot-password/', {'email': 'unknown@example.test'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(send_email.call_count, 1)

    @override_settings(PASSWORD_RESET_TIMEOUT=1)
    @patch.dict('os.environ', {
        'BREVO_EMAIL': 'sender@example.test',
        'BREVO_API_KEY': 'mock-api-key',
    })
    @patch('api.views.requests.post')
    def test_expired_link_cannot_reset_password(self, send_email):
        send_email.return_value = Mock(status_code=201)
        send_email.return_value.raise_for_status.return_value = None
        self.client.post('/api/auth/forgot-password/', {'email': self.user.email})
        message = send_email.call_args.kwargs['json']
        link = unescape(message['htmlContent'].split('href="', 1)[1].split('"', 1)[0])
        values = parse_qs(urlsplit(link).query)

        with patch.object(default_token_generator, '_now', return_value=default_token_generator._now() + timedelta(seconds=2)):
            response = self.client.post('/api/auth/reset-password/', {
                'uid': values['uid'][0],
                'token': values['token'][0],
                'password': 'NewSecurePass21!',
            })
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OriginalPass21!'))
