from django.test import TestCase


class RegistrationTests(TestCase):
    def register(self, email):
        return self.client.post('/api/auth/register/', {
            'email': email,
            'first_name': 'Retail',
            'last_name': 'Tester',
            'password': 'StrongPassword21!',
            'confirm_password': 'StrongPassword21!',
        })

    def test_people_with_same_email_prefix_can_register(self):
        first = self.register('retail@one.example')
        second = self.register('retail@two.example')
        self.assertEqual(first.status_code, 201, first.content)
        self.assertEqual(second.status_code, 201, second.content)
        self.assertNotEqual(first.json()['user']['username'], second.json()['user']['username'])

    def test_email_is_unique_ignoring_case(self):
        self.assertEqual(self.register('Retail@one.example').status_code, 201)
        second = self.register('retail@one.example')
        self.assertEqual(second.status_code, 400)
        self.assertIn('email', second.json())

    def test_login_accepts_email_with_different_case(self):
        self.assertEqual(self.register('Retail@one.example').status_code, 201)
        response = self.client.post('/api/auth/login/', {
            'email': 'RETAIL@ONE.EXAMPLE',
            'password': 'StrongPassword21!',
        })
        self.assertEqual(response.status_code, 200)

    def test_email_is_required(self):
        response = self.client.post('/api/auth/register/', {
            'password': 'StrongPassword21!',
            'confirm_password': 'StrongPassword21!',
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.json())
