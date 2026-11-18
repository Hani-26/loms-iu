"""The professor's diagrams must remain private even when asset URLs are known."""
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from repository.models import UserRole


def test_private_diagram_workspace(course, client):
    user = course["users"]["administrator"]
    client.force_login(user)
    assert client.get("/professor/diagrams/").status_code == 403
    assert client.get("/professor/diagrams/classes/puml/").status_code == 403
    permission, _ = Permission.objects.get_or_create(
        content_type=ContentType.objects.get_for_model(UserRole),
        codename="view_professor_diagrams",
        defaults={"name": "View private professor diagrams"},
    )
    user.user_permissions.add(permission)
    assert client.get("/professor/diagrams/").status_code == 200
    assert client.get("/professor/diagrams/classes/puml/").status_code == 200
    client.force_login(course["users"]["coordinator"])
    assert client.get("/professor/diagrams/classes/svg/").status_code == 403
