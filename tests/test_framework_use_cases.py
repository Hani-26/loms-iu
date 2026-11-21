"""Exercise framework-owned use cases through their real configured HTTP routes."""

import pytest
from django.contrib.auth import SESSION_KEY, views as auth
from django.urls import resolve, reverse
from django.views.i18n import set_language


@pytest.mark.parametrize(
    "route,handler",
    [
        ("login", auth.LoginView),
        ("set_language", set_language),
        ("password_change", auth.PasswordChangeView),
    ],
)
def test_framework_use_case_routes_resolve_to_expected_handlers(route, handler):
    callback = resolve(reverse(route)).func
    assert getattr(callback, "view_class", callback) is handler


def test_authenticate_through_login_form_and_resume_assigned_section(course, client):
    instructor = course["users"]["instructor"]
    section = course["sections"][0]
    destination = reverse(
        "section",
        kwargs={
            "offering_id": course["offering"].pk,
            "section_id": section.pk,
        },
    )
    response = client.post(
        reverse("login"),
        {
            "username": instructor.username,
            "password": "Strong!Course#1447",
            "next": destination,
        },
        follow=True,
    )
    assert response.status_code == 200
    assert response.redirect_chain == [(destination, 302)]
    assert int(client.session[SESSION_KEY]) == instructor.pk
    assert response.context["group"].id == section.pk


@pytest.mark.parametrize("inactive", [False, True])
def test_rejected_login_does_not_create_an_authenticated_session(course, client, inactive):
    instructor = course["users"]["instructor"]
    password = "incorrect-password"
    if inactive:
        instructor.is_active = False
        instructor.save(update_fields=["is_active"])
        password = "Strong!Course#1447"
    response = client.post(
        reverse("login"),
        {
            "username": instructor.username,
            "password": password,
        },
    )
    assert response.status_code == 200
    assert response.context["form"].errors
    assert SESSION_KEY not in client.session


@pytest.mark.parametrize("language,direction", [("en", "ltr"), ("ar", "rtl")])
def test_switch_language_returns_to_the_same_authenticated_section(
    course, client, language, direction
):
    instructor = course["users"]["instructor"]
    client.force_login(instructor)
    section = course["sections"][0]
    destination = reverse(
        "section",
        kwargs={
            "offering_id": course["offering"].pk,
            "section_id": section.pk,
        },
    )
    response = client.post(
        reverse("set_language"),
        {
            "language": language,
            "next": destination,
        },
        follow=True,
    )
    assert response.status_code == 200
    assert response.redirect_chain == [(destination, 302)]
    assert client.cookies["django_language"].value == language
    assert f'lang="{language}" dir="{direction}"'.encode() in response.content
    assert int(client.session[SESSION_KEY]) == instructor.pk
    assert response.context["group"].id == section.pk


def test_password_change_mismatch_then_success_and_new_login(course, client):
    instructor = course["users"]["instructor"]
    client.force_login(instructor)
    change = reverse("password_change")
    new_password = "Changed!Faculty#1448"
    response = client.post(
        change,
        {
            "old_password": "Strong!Course#1447",
            "new_password1": new_password,
            "new_password2": "DoesNotMatch!1448",
        },
    )
    assert response.status_code == 200
    assert "new_password2" in response.context["form"].errors
    instructor.refresh_from_db()
    assert instructor.check_password("Strong!Course#1447")
    response = client.post(
        change,
        {
            "old_password": "Strong!Course#1447",
            "new_password1": new_password,
            "new_password2": new_password,
        },
        follow=True,
    )
    assert response.status_code == 200
    assert response.redirect_chain == [(reverse("password_change_done"), 302)]
    assert int(client.session[SESSION_KEY]) == instructor.pk
    client.logout()
    assert not client.login(username=instructor.username, password="Strong!Course#1447")
    assert client.login(username=instructor.username, password=new_password)
