"""Exercise report preview and reversible deletion through HTTP."""
from repository import models


def test_preview_and_trash_restore_preserve_data(course, client):
    offering = course["offering"]
    base = f"/courses/{offering.id}/"
    client.force_login(course["users"]["instructor"])
    assert client.get(base + "preview/pdf/").status_code == 403
    assert client.post("/trash/action/", {"action": "trash", "offering_id": offering.id}).status_code == 403
    client.force_login(offering.coordinator)
    assert client.get(base + "preview/").status_code == 200
    preview = client.get(base + "preview/pdf/")
    assert preview.content.startswith(b"%PDF-")
    assert preview["Content-Disposition"].startswith("inline")
    assert preview["X-Frame-Options"] == "SAMEORIGIN"

    assert client.post("/trash/action/", {"action": "trash", "offering_id": offering.id}).status_code == 302
    assert client.get(base + "export/docx/").status_code == 400
    assert client.get("/trash/").context["trash"][0]["id"] == offering.id
    assert client.post("/trash/action/", {"action": "undo"}).status_code == 302
    assert client.get(base).status_code == 200
    assert models.Mark.objects.filter(enrollment__section__offering=offering).count() == 4
    assert client.post("/trash/action/", {"action": "undo"}).status_code == 400


def test_semester_trash_only_moves_reviewed_drafts(course, client):
    offering = course["offering"]
    other = models.CourseOffering.objects.create(course_code="Other", hijri_year=offering.hijri_year,
                                                   semester=offering.semester, coordinator=offering.coordinator)
    models.Report.objects.create(offering=other, state="approved", hijri_date="1447-09-15")
    client.force_login(offering.coordinator)
    payload = {"action": "semester", "year": offering.hijri_year, "semester": offering.semester}
    assert client.post("/trash/action/", {**payload, "course_ids": []}).status_code == 400
    assert client.post("/trash/action/", {**payload, "course_ids": [offering.id]}).status_code == 302
    other.refresh_from_db()
    assert other.trashed_at is None
    assert client.post("/trash/action/", {"action": "restore", "offering_id": offering.id}).status_code == 302
    assert client.post("/trash/action/", {"action": "undo"}).status_code == 302
    assert models.CourseOffering.objects.get(pk=offering.id).trashed_at is not None


def test_permanent_deletion_requires_trashed_draft_and_keeps_audit_history(course, client):
    offering = course["offering"]
    path = "/trash/action/"
    payload = {"offering_id": offering.id, "action": "purge"}
    client.force_login(course["users"]["instructor"])
    assert client.post(path, payload).status_code == 403
    client.force_login(offering.coordinator)
    assert client.get(path, payload).status_code == 405
    assert client.post(path, payload).status_code == 400

    other = models.CourseOffering.objects.create(
        course_code="Other draft", hijri_year=offering.hijri_year,
        semester=offering.semester, coordinator=offering.coordinator,
    )
    models.Report.objects.create(offering=other, hijri_date="1447-09-15")
    assert client.post(path, {"action": "semester", "year": offering.hijri_year,
                              "semester": offering.semester,
                              "course_ids": [offering.id, other.id]}).status_code == 302
    assert b'value="purge"' in client.get("/trash/").content
    offering.report.state = "approved"
    offering.report.save(update_fields=["state"])
    assert client.post(path, payload).status_code == 400
    offering.report.state = "draft"
    offering.report.save(update_fields=["state"])

    assert client.post(path, payload).status_code == 302
    assert not models.CourseOffering.objects.filter(pk=offering.id).exists()
    assert not models.Mark.objects.filter(question_id__in=[q.id for q in course["questions"]]).exists()
    assert set(models.AuditEntry.objects.filter(
        offering__isnull=True, deleted_offering_id=offering.id
    ).values_list("field", flat=True)) == {"trashed", "permanently_deleted"}
    assert client.post(path, payload).status_code == 400
    assert client.post(path, {"action": "undo"}).status_code == 302
    other.refresh_from_db()
    assert other.trashed_at is None

def test_admin_can_archive_section_submitted_course_without_resetting_it(course, client):
    report = course["offering"].report
    report.state = "section_submitted"
    report.save()
    client.force_login(course["users"]["administrator"])
    values = {"action": "trash", "offering_id": course["offering"].pk}
    assert client.post("/trash/action/", values).status_code == 302
    report.refresh_from_db()
    assert report.state == "section_submitted"
    assert client.post("/trash/action/", {**values, "action": "restore"}).status_code == 302
    report.refresh_from_db()
    assert report.state == "section_submitted"
