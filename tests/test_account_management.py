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


    def test_edit_details_roles_password_and_keep_password(self):
        self.client.force_login(self.admin)
        url = f"/accounts/manage/{self.instructor.pk}/"
        data = {"username": "renamed", "first_name": "Demo", "last_name": "Teacher", "email": "demo@example.com", "is_active": "on", "roles": ["instructor", "coordinator"], "password": "Updated!98341"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.instructor.refresh_from_db()
        self.assertTrue(self.instructor.check_password(data["password"]))
        self.assertEqual(self.instructor.username, "renamed")
        self.assertEqual(self.instructor.email, "demo@example.com")
        self.assertEqual(set(self.instructor.loms_role.values_list("role", flat=True)), {"instructor", "coordinator"})
        data["password"] = ""
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.instructor.refresh_from_db()
        self.assertTrue(self.instructor.check_password("Updated!98341"))

    def test_edit_and_delete_require_admin(self):
        self.client.force_login(self.instructor)
        url = f"/accounts/manage/{self.admin.pk}/"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {"action": "delete", "confirm_username": "admin"}).status_code, 403)

    def test_delete_confirmation_and_self_protection(self):
        self.client.force_login(self.admin)
        url = f"/accounts/manage/{self.instructor.pk}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {"action": "delete", "confirm_username": "wrong"}).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.instructor.pk).exists())
        self.assertEqual(self.client.post(url, {"action": "delete", "confirm_username": "teacher"}).status_code, 302)
        self.assertFalse(get_user_model().objects.filter(pk=self.instructor.pk).exists())
        self.assertEqual(self.client.post(f"/accounts/manage/{self.admin.pk}/", {"action": "delete", "confirm_username": "admin"}).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.admin.pk).exists())

    def test_invalid_edit_is_atomic_and_self_demotion_blocked(self):
        self.client.force_login(self.admin)
        url = f"/accounts/manage/{self.instructor.pk}/"
        data = {"username": "admin", "roles": ["coordinator"], "is_active": "on"}
        self.assertEqual(self.client.post(url, data).status_code, 200)
        self.instructor.refresh_from_db()
        self.assertEqual(self.instructor.username, "teacher")
        self.assertEqual(list(self.instructor.loms_role.values_list("role", flat=True)), ["instructor"])
        data["roles"] = ["instructor"]
        self.assertEqual(self.client.post(f"/accounts/manage/{self.admin.pk}/", data).status_code, 200)
        self.assertTrue(self.admin.loms_role.filter(role="administrator").exists())


    def test_linked_account_deletion_preserves_records(self):
        from repository.models import CourseOffering
        course = CourseOffering.objects.create(course_code="DEMO", hijri_year=1447, semester=1, coordinator=self.instructor)
        self.client.force_login(self.admin)
        response = self.client.post(f"/accounts/manage/{self.instructor.pk}/", {"action": "delete", "confirm_username": "teacher"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "مرتبط بمقررات أو سجل تغييرات")
        self.assertTrue(CourseOffering.objects.filter(pk=course.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.instructor.pk).exists())

    def test_edit_csrf_and_password_validation(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        url = f"/accounts/manage/{self.instructor.pk}/"
        self.assertEqual(client.post(url, {"action": "delete"}).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url, {"username": "changed", "roles": ["instructor"], "password": "123", "is_active": "on"}).status_code, 200)
        self.instructor.refresh_from_db()
        self.assertEqual(self.instructor.username, "teacher")

    def test_creation_email_failure_rolls_back_whole_account(self):
        from unittest.mock import patch
        from django.core.exceptions import ValidationError
        from services.accounts import AccountService
        values = {"username": "rollback", "full_name": "Demo Teacher", "email": "demo@example.com", "roles": ["instructor"], "password": "Unique!9384word"}
        original = get_user_model().full_clean
        def validate(user, *args, **kwargs):
            if user.email:
                raise ValidationError("Email rejected")
            return original(user, *args, **kwargs)
        with patch.object(get_user_model(), "full_clean", validate):
            with self.assertRaises(ValidationError):
                AccountService().create(self.admin.pk, values)
        self.assertFalse(get_user_model().objects.filter(username="rollback").exists())

    def test_account_filters_pagination_and_arabic_labels(self):
        self.client.force_login(self.admin)
        for index in range(27):
            user = get_user_model().objects.create_user(f"faculty{index:02}")
            UserRole.objects.create(user=user, role="coordinator")
        response = self.client.get("/accounts/manage/", {"role": "coordinator", "q": "faculty"})
        self.assertEqual(len(response.context["accounts"]), 25)
        self.assertContains(response, "اسم المستخدم")
        self.assertContains(response, "الاسم الكامل")
        self.assertContains(response, "نشط")
        self.assertNotContains(response, ">Username<")
        response = self.client.get("/accounts/manage/", {"role": "coordinator", "q": "faculty", "page": 2})
        self.assertEqual(len(response.context["accounts"]), 2)
        self.client.cookies["django_language"] = "en"
        self.assertContains(self.client.get("/accounts/manage/"), "Create an account")
