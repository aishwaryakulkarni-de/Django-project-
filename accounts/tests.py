from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


class AuthTests(APITestCase):
    def test_register_then_token_then_me(self):
        register = self.client.post(
            "/api/auth/register/",
            {
                "username": "nina",
                "password": "NinaPass123",
                "email": "nina@school.test",
                "first_name": "Nina",
                "last_name": "Shah",
            },
            format="json",
        )
        self.assertEqual(register.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", register.data)

        token = self.client.post(
            "/api/auth/token/",
            {"username": "nina", "password": "NinaPass123"},
            format="json",
        )
        self.assertEqual(token.status_code, status.HTTP_200_OK)
        self.assertIn("access", token.data)
        self.assertIn("refresh", token.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], "nina")
        self.assertIsNone(me.data["student_id"])

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "nina", "password": "12345678", "email": "nina@school.test"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_me_requires_a_token(self):
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(User.objects.filter(username="nina").exists())

    def test_refresh_returns_a_new_access_token(self):
        user = User.objects.create_user("nina", password="NinaPass123")
        login = self.client.post(
            "/api/auth/token/",
            {"username": "nina", "password": "NinaPass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        old_refresh = login.data["refresh"]

        refreshed = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK)
        self.assertIn("access", refreshed.data)
        # ROTATE_REFRESH_TOKENS is on, so a new refresh token is returned.
        self.assertIn("refresh", refreshed.data)
        self.assertNotEqual(refreshed.data["refresh"], old_refresh)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refreshed.data['access']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], user.username)

        # The old refresh token was blacklisted after rotation.
        reuse = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(reuse.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_the_refresh_token(self):
        User.objects.create_user("nina", password="NinaPass123")
        login = self.client.post(
            "/api/auth/token/",
            {"username": "nina", "password": "NinaPass123"},
            format="json",
        )
        access = login.data["access"]
        refresh = login.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout = self.client.post(
            "/api/auth/logout/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(logout.status_code, status.HTTP_200_OK)

        blocked = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_access_token_is_rejected(self):
        user = User.objects.create_user("nina", password="NinaPass123")
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token
        # Pretend the 60-minute access lifetime has already passed.
        access.set_exp(from_time=timezone.now() - timedelta(hours=2))

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(access)}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_401_UNAUTHORIZED)

        # A valid refresh token still issues a new access token.
        renewed = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": str(refresh)},
            format="json",
        )
        self.assertEqual(renewed.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {renewed.data['access']}")
        me_again = self.client.get("/api/auth/me/")
        self.assertEqual(me_again.status_code, status.HTTP_200_OK)
