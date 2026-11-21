"""The professor's diagrams must remain private even when asset URLs are known."""

from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from xml.etree import ElementTree
from repository.models import UserRole
from services.diagram_workspace import DIAGRAMS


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
    page = client.get("/professor/diagrams/")
    assert page.status_code == 200
    assert b"2026-11-21" in page.content
    assert b'data-version="' in page.content
    assert "report_lifecycle" in dict(page.context["diagrams"])
    assert client.get("/professor/diagrams/classes/puml/").status_code == 200
    for key, _ in DIAGRAMS:
        for extension, prefix in [("png", b"\x89PNG"), ("svg", b"<?xml"), ("puml", b"@startuml")]:
            response = client.get(f"/professor/diagrams/{key}/{extension}/?v=test")
            assert response.status_code == 200, (key, extension)
            if extension == "svg":
                assert ElementTree.fromstring(response.content).tag.endswith("svg")
            else:
                assert response.content.startswith(prefix), (key, extension)
            assert "no-store" in response["Cache-Control"]
    client.force_login(course["users"]["coordinator"])
    assert client.get("/professor/diagrams/classes/svg/").status_code == 403


def test_diagram_version_changes_after_published_image_changes(tmp_path, monkeypatch):
    from services import diagram_workspace

    monkeypatch.setattr(
        diagram_workspace, "__file__", str(tmp_path / "services" / "diagram_workspace.py")
    )
    monkeypatch.setattr(diagram_workspace, "DIAGRAMS", (("classes", "Class model"),))
    assets = tmp_path / "docs" / "diagrams"
    assets.mkdir(parents=True)
    for extension in ("puml", "svg", "png"):
        (assets / f"classes.{extension}").write_bytes(b"first published version")
    before = diagram_workspace.diagram_revision()
    (assets / "classes.svg").write_bytes(b"updated published image")
    assert diagram_workspace.diagram_revision() != before
