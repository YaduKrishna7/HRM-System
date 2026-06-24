from django.test import TestCase, Client
from django.urls import reverse
from .models import CustomUser

class UserModelTest(TestCase):
    def test_create_user(self):
        user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123',
            role='EMP'
        )
        self.assertEqual(user.role, 'EMP')
        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(user.check_password('TestPass123'))

class RegistrationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.register_url = reverse('register')

    def test_valid_registration(self):
        response = self.client.post(self.register_url, {
            'username': 'newuser',
            'email': 'new@example.com',
            'phone': '1234567890',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
            'role': 'EMP'
        })
        # Ensure redirect on success
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard'))
        # Check user was created
        self.assertTrue(CustomUser.objects.filter(username='newuser').exists())

    def test_invalid_registration(self):
        response = self.client.post(self.register_url, {
            'username': '',  # missing username
            'email': 'invalidemail',
            'password1': '123',
            'password2': '456',
            'role': 'INVALID'
        })
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response, 'form', 'username', 'This field is required.')
        self.assertFalse(CustomUser.objects.filter(email='invalidemail').exists())

class ProfileUpdateTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = CustomUser.objects.create_user(username='testuser', password='testpass')
        self.client.login(username='testuser', password='testpass')

    def test_profile_update(self):
        response = self.client.post(reverse('profile'), {
            'username': 'testuser',
            'email': 'updated@example.com',
            'phone': '9876543210'
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'updated@example.com')
        self.assertEqual(response.status_code, 302)  # Redirect to profile
