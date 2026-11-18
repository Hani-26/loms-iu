"""Preview never writes, and confirmation rejects tampering and stale rosters."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from repository import models as m
from services.roster import ImportService


def test_preview_confirm_stale_and_permissions(course):
    section = course["sections"][0]
    args = (section.instructor_id, section.offering_id, section.id)
    service = ImportService()
    content = b"number,name,status\nNEW,New Student,active\n"
    preview = service.preview(*args, "r.csv", content)
    assert not m.Student.objects.filter(number="NEW").exists()
    assert preview["changes"][0]["action"] == "add"
    assert service.confirm(*args, preview) == 1
    with pytest.raises(ValueError):
        service.confirm(*args, preview)
    with pytest.raises(PermissionError):
        service.preview(course["users"]["other"].id, *args[1:], "r.csv", content)
    section.offering.report.state = "approved"
    report = m.Report.objects.get(offering=section.offering)
    report.state = "approved"
    report.save()
    with pytest.raises(ValueError):
        service.confirm(*args, preview)


def test_preview_http_confirm_and_tampering(course, client):
    section = course["sections"][0]
    client.force_login(course["users"]["instructor"])
    url = f"/courses/{section.offering_id}/sections/{section.id}/roster-import/"
    response = client.post(url, {"file": SimpleUploadedFile("r.csv", b"number,name,status\nNEW,New Student,active\n")})
    assert response.status_code == 200
    assert not m.Student.objects.filter(number="NEW").exists()
    token = response.context["token"]
    response = client.post(url, {"action": "confirm", "preview": token + "x"})
    assert response.context["import_error"]
    assert not m.Student.objects.filter(number="NEW").exists()
    assert client.post(url, {"action": "confirm", "preview": token}).status_code == 302
    assert m.Student.objects.filter(number="NEW").exists()
