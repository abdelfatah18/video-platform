from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthAPITests(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self, **overrides):
        data = {
            "username": "sara",
            "email": "sara@example.com",
            "password": "Str0ng-Pass-9271",
        }
        data.update(overrides)
        return self.client.post("/api/v1/auth/register/", data, format="json")

    def test_register_returns_user_and_tokens(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertFalse(response.data["user"]["is_staff"])
        self.assertNotIn("password", response.data["user"])

    def test_register_cannot_create_staff(self):
        self.register(is_staff=True, is_superuser=True)
        user = User.objects.get(username="sara")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_weak_password_is_rejected(self):
        response = self.register(password="12345678")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_duplicate_email_is_rejected(self):
        self.register()
        response = self.register(username="sara2", email="SARA@example.com")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_and_me(self):
        self.register()
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "sara", "password": "Str0ng-Pass-9271"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], "sara")

    def test_me_requires_authentication(self):
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
