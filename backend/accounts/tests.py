from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from lists.models import Company

from .models import UserProfile

User = get_user_model()


class AccountsAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.company = Company.objects.create(name="Acme")
        self.user = User.objects.create_user(username="alice", password="secret")
        UserProfile.objects.create(user=self.user, company=self.company)

    def test_login_returns_token_and_company(self):
        response = self.client.post(
            "/api/accounts/login/",
            {"username": "alice", "password": "secret"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["username"], "alice")
        self.assertEqual(response.data["company"], "Acme")

    def test_login_invalid_credentials(self):
        response = self.client.post(
            "/api/accounts/login/",
            {"username": "alice", "password": "wrong"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_login_without_company_profile_rejected(self):
        User.objects.create_user(username="nocompany", password="secret")
        response = self.client.post(
            "/api/accounts/login/",
            {"username": "nocompany", "password": "secret"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_me_and_logout(self):
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

        me = self.client.get("/api/accounts/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data, {"username": "alice", "company": "Acme"})

        logout = self.client.post("/api/accounts/logout/")
        self.assertEqual(logout.status_code, 204)
        self.assertFalse(Token.objects.filter(user=self.user).exists())

        me_after = self.client.get("/api/accounts/me/")
        self.assertEqual(me_after.status_code, 401)
