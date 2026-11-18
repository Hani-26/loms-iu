from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import load_workbook

from repository.models import Mark


def test_marks_excel_preview_then_commit(course, client):
    client.force_login(course["users"]["instructor"])
    section = course["sections"][0]
    learner = course["enrollments"][0]
    question = course["questions"][0]
    mark = Mark.objects.get(enrollment=learner, question=question)
    url = f"/courses/{course['offering'].id}/sections/{section.id}/marks-import/"
    template = client.get(url + "?template=xlsx")
    assert template.status_code == 200
    workbook = load_workbook(BytesIO(template.content))
    workbook["Marks"]["C2"] = 9
    buffer = BytesIO()
    workbook.save(buffer)
    preview = client.post(url, {"file": SimpleUploadedFile("marks.xlsx", buffer.getvalue())})
    assert preview.status_code == 200 and preview.context["token"]
    assert Mark.objects.get(pk=mark.pk).value == 8
    assert client.post(url, {"action": "confirm", "preview": preview.context["token"]}).status_code == 302
    assert Mark.objects.get(pk=mark.pk).value == 9


def test_marks_csv_rejects_bad_rows_and_stale_preview(course, client):
    client.force_login(course["users"]["instructor"])
    section = course["sections"][0]
    learner = course["enrollments"][0]
    first, second = course["questions"][:2]
    url = f"/courses/{course['offering'].id}/sections/{section.id}/marks-import/"
    header = "student_number,question_id,mark_or_response\n"
    good = f"S1,{first.id},9\n"
    invalid = f"S1,{second.id},11\n"
    rejected = client.post(url, {"file": SimpleUploadedFile("marks.csv", (header + good + invalid).encode())})
    assert "Row 3" in rejected.context["import_error"]
    assert Mark.objects.get(enrollment=learner, question=first).value == 8
    preview = client.post(url, {"file": SimpleUploadedFile("marks.csv", (header + good).encode())})
    Mark.objects.filter(enrollment=learner, question=first).update(value=7)
    stale = client.post(url, {"action": "confirm", "preview": preview.context["token"]})
    assert stale.context["import_error"]
    assert Mark.objects.get(enrollment=learner, question=first).value == 7
