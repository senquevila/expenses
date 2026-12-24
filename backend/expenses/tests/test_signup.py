import re
from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from expenses.models import EmailVerification

SIGNUP = {"username": "nuevo", "email": "nuevo@example.com", "password": "Sup3r-secret-pw"}


class TestSignup(TestCase):
    def setUp(self):
        cache.clear()  # reset the anon throttle between tests

    def signup(self):
        response = self.client.post(reverse("api-auth-signup"), SIGNUP)
        self.assertEqual(response.status_code, 201)
        return re.search(r"\b(\d{8})\b", mail.outbox[-1].body).group(1)

    def verify(self, code):
        return self.client.post(reverse("api-auth-verify"), {"username": "nuevo", "code": code})

    def login(self):
        data = {"username": "nuevo", "password": SIGNUP["password"]}
        return self.client.post(reverse("api-auth-login"), data).status_code

    def test_full_flow_needs_code_then_admin_approval(self):
        code = self.signup()
        self.assertEqual(mail.outbox[0].to, ["nuevo@example.com"])
        self.assertEqual(self.login(), 400)  # inactive
        self.assertEqual(self.verify(code).status_code, 200)
        self.assertEqual(self.login(), 400)  # verified but not approved
        User.objects.filter(username="nuevo").update(is_active=True)  # admin approves
        self.assertEqual(self.login(), 200)

    def test_wrong_code_attempts_are_limited(self):
        code = self.signup()
        wrong = f"{(int(code) + 1) % 10**8:08d}"
        for _ in range(EmailVerification.MAX_ATTEMPTS):
            self.assertEqual(self.verify(wrong).status_code, 400)
        self.assertEqual(self.verify(code).status_code, 400)  # locked even with the right code

    def test_expired_code_and_resend(self):
        self.signup()
        old = timezone.now() - EmailVerification.CODE_TTL - timedelta(minutes=1)
        EmailVerification.objects.update(sent_at=old)
        self.assertEqual(self.client.post(reverse("api-auth-resend"), {"username": "nuevo"}).status_code, 204)
        new_code = re.search(r"\b(\d{8})\b", mail.outbox[-1].body).group(1)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(self.verify(new_code).status_code, 200)

    def test_rejects_duplicates_and_weak_password(self):
        self.signup()
        dup = self.client.post(reverse("api-auth-signup"), {**SIGNUP, "username": "otro", "email": "NUEVO@example.com"})
        self.assertIn("email", dup.json())
        weak_data = {**SIGNUP, "username": "x", "email": "x@x.com", "password": "123"}
        weak = self.client.post(reverse("api-auth-signup"), weak_data)
        self.assertIn("password", weak.json())
