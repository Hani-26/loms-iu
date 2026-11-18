from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from repository.models import UserRole


class AccountManagementTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user("admin", password="Test!9384word")
        UserRole.objects.create(user=self.admin, role="administrator")
        self.instructor = get_user_model().objects.create_user("teacher")
        UserRole.objects.create(user=self.instructor, role="instructor")

    def test_only_admin_can_create_accounts(self):
        data = {"username": "newteacher", "password": "Demo!9384word", "roles": ["instructor", "coordinator"]}
        self.assertEqual(self.client.post("/accounts/manage/", data).status_code, 302)
        self.client.force_login(self.instructor)
        self.assertEqual(self.client.post("/accounts/manage/", data).status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username="newteacher").exists())
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post("/accounts/manage/", data).status_code, 302)
        user = get_user_model().objects.get(username="newteacher")
        self.assertTrue(user.check_password(data["password"]))
        self.assertEqual(set(UserRole.objects.filter(user=user).values_list("role", flat=True)), {"instructor", "coordinator"})

    def test_invalid_roles_do_not_create_user(self):
        self.client.force_login(self.admin)
        for roles in (["superuser"], ["administrator", "instructor"]):
            self.assertEqual(self.client.post("/accounts/manage/", {"username": "invalid", "password": "Demo!9384word", "roles": roles}).status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="invalid").exists())

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post("/accounts/manage/", {}).status_code, 403)
