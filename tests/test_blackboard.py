"""Mapped imports are explicit, atomic and stale-preview safe."""
from decimal import Decimal
import pytest
from services.blackboard import BlackboardImportService, read_export


def test_mapped_marks_and_grades(course):
    service = BlackboardImportService()
    args = [course["users"]["instructor"].pk, course["offering"].pk, course["sections"][0].pk]
    question = course["questions"][0]
    rows = read_export("grades.csv", b"Student ID,Question 1,Final Grade\nS1,9,B+\n")
    preview = service.preview_columns(*args, rows, 0, {1: str(question.pk), 2: "grade"})
    assert preview["marks"][0]["old"] == "8.00"
    service.confirm_columns(*args, preview)
    enrollment = course["enrollments"][0]
    enrollment.refresh_from_db()
    assert enrollment.letter_grade == "B+" and enrollment.grade_override
    assert enrollment.marks.get(question=question).value == Decimal(9)
    with pytest.raises(ValueError):
        service.confirm_columns(*args, preview)


def test_bad_mapping_preserves_marks(course):
    service = BlackboardImportService()
    args = [course["users"]["instructor"].pk, course["offering"].pk, course["sections"][0].pk]
    question = course["questions"][0]
    for rows in [
        [["ID", "Q"], ["S1", "11"]],
        [["ID", "Q"], ["S1", "9"], ["S1", "8"]],
        [["ID", "Q"], ["unknown", "8"]],
    ]:
        with pytest.raises(ValueError):
            service.preview_columns(*args, rows, 0, {1: str(question.pk)})
    assert course["enrollments"][0].marks.get(question=question).value == Decimal(8)


def test_utf16_tsv_preserves_leading_zeroes():
    assert read_export("grades.tsv", "ID\tGrade\n00123\tA\n".encode("utf-16"))[1][0] == "00123"


def test_blackboard_screen(course, client):
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/blackboard-import/"
    assert client.get(root).status_code == 200

def test_blackboard_upload_map_confirm_http(course, client):
    from django.core.files.uploadedfile import SimpleUploadedFile
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/blackboard-import/"
    response = client.post(root, {"file": SimpleUploadedFile("export.csv", b"ID,Q1\nS1,9\n")})
    assert response.status_code == 200
    source = response.context["source_token"]
    response = client.post(root, {"action": "map", "source": source, "student_column": "0", "column_0": "", "column_1": str(course["questions"][0].pk)})
    assert response.context["preview_token"]
    response = client.post(root, {"action": "confirm", "preview": response.context["preview_token"]})
    assert response.status_code == 302
    assert course["enrollments"][0].marks.get(question=course["questions"][0]).value == Decimal(9)

def test_blackboard_never_interprets_numeric_mcq_scores_as_responses(course):
    question = course["questions"][0]
    question.answer_key = "B"
    question.save()
    with pytest.raises(ValueError):
        BlackboardImportService().preview_columns(
            course["users"]["instructor"].pk, course["offering"].pk, course["sections"][0].pk,
            [["ID", "Score"], ["S1", "9"]], 0, {1: str(question.pk)})
    assert course["enrollments"][0].marks.get(question=question).value == Decimal(8)
