from django.contrib.auth.models import User
from django.test import TestCase


class AuthTestCase(TestCase):
    """TestCase whose client is logged in, since the API requires auth."""

    def setUp(self):
        self.client.force_login(User.objects.get_or_create(username="tester")[0])
