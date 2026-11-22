"""Overall-score estimates retain scope, provenance, decimal rules and normal workflows."""

from copy import deepcopy
from dataclasses import replace
from decimal import Decimal, localcontext
from unittest.mock import patch
import pytest
from domain.objects import OverallScore, MarkSpec
from domain.proportional_marks import proportional_marks
from domain.calculation import compute
from repository import models as m
from services.proportional import ProportionalService
from services.teaching import TeachingService

D = Decimal


def scope(course, role="instructor"):
    return (course["users"][role].pk, course["offering"].pk, course["sections"][0].pk)


def score(course, earned="60", maximum="100", assessment=None):
    return OverallScore(course["enrollments"][0].pk, D(earned), D(maximum), assessment)


def test_proportional_preview_confirm_and_provenance(course):
    service = ProportionalService()
    args = scope(course)
    preview = service.preview(*args, score(course))
    assert [row["value"] for row in preview["changes"]] == ["6.00", "6.00"]
    assert set(
        m.Mark.objects.filter(enrollment=course["enrollments"][0]).values_list("value", flat=True)
    ) == {D(8)}
    service.confirm(*args, preview)
    marks = course["enrollments"][0].marks.all()
    assert set(marks.values_list("value", "source", "response")) == {(D(6), "overall", "")}
    result = compute(service.snapshot(args[1]))[0]
    assert result.sections[args[2]].actual == D(60)
    assert result.actual == D(70)  # The other section remains at 80%; normal weighting survives.
    assert m.AuditEntry.objects.filter(field="source", current="overall").count() == 2
    assert m.AuditEntry.objects.filter(field="value", reason__contains="60/100").count() == 2
    with pytest.raises(ValueError):
        service.confirm(*args, preview)


@pytest.mark.parametrize(
    "earned,maximum",
    [
        ("101", "100"),
        ("-1", "100"),
        ("1", "0"),
        ("NaN", "100"),
        ("Infinity", "100"),
        ("1.001", "100"),
    ],
)
def test_invalid_overall_score_is_atomic(course, earned, maximum):
    with pytest.raises(ValueError):
        ProportionalService().preview(*scope(course), score(course, earned, maximum))
    assert set(course["enrollments"][0].marks.values_list("value", flat=True)) == {D(8)}


def test_proportional_decimal_context_and_half_up(course):
    service = ProportionalService()
    group = service.group(service.snapshot(course["offering"].pk), course["sections"][0].pk)
    item = replace(group.items[0], max_mark=D("0.05"))
    group = replace(group, items=(item,))
    with localcontext() as context:
        context.prec = 6
        assert proportional_marks(group, score(course, "10"))[0].value == D("0.01")
    with localcontext() as context:
        context.prec = 50
        assert proportional_marks(group, score(course, "10"))[0].value == D("0.01")
    assert proportional_marks(group, score(course, "0"))[0].value == 0
    assert proportional_marks(group, score(course, "100"))[0].value == D("0.05")


@pytest.mark.parametrize(
    "role", ["other", "coordinator", "administrator", "department_head", "quality_reviewer"]
)
def test_estimate_permission_scope(course, role):
    with pytest.raises(PermissionError):
        ProportionalService().preview(*scope(course, role), score(course))


def test_estimate_blocks_approved_foreign_and_unlinked_data(course):
    service = ProportionalService()
    args = scope(course)
    with pytest.raises(ValueError):
        service.preview(*args, replace(score(course), enrollment_id=course["enrollments"][1].pk))
    with pytest.raises(ValueError):
        service.preview(*args, replace(score(course), assessment_id=999999))
    course["questions"][0].links.all().delete()
    with pytest.raises(ValueError):
        service.preview(*args, score(course))
    report = course["offering"].report
    report.state = "approved"
    report.save()
    with pytest.raises(ValueError):
        service.preview(*args, score(course))


def test_mcq_estimate_is_not_fabricated_response_or_rekeyed(course):
    question = course["questions"][0]
    question.answer_key = "A"
    question.save()
    service = ProportionalService()
    args = scope(course)
    service.confirm(*args, service.preview(*args, score(course)))
    mark = course["enrollments"][0].marks.get(question=question)
    assert (mark.value, mark.source, mark.response) == (D(6), "overall", "")
    from domain.marking import mcq_rekey_specs

    group = service.group(service.snapshot(args[1]), args[2])
    assert list(mcq_rekey_specs(group, group.items[0])) == []
    TeachingService().save_marks(*args, (MarkSpec(mark.enrollment_id, question.pk, response="A"),))
    mark.refresh_from_db()
    assert (mark.value, mark.source, mark.response) == (D(10), "entered", "A")


def test_estimate_rollback_on_second_write(course):
    service = ProportionalService()
    args = scope(course)
    preview = service.preview(*args, score(course))
    original = service._save_mark
    calls = []

    def fail_second(*values, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise ValueError("simulated storage failure")
        return original(*values, **kwargs)

    count = m.AuditEntry.objects.count()
    with patch.object(service, "_save_mark", side_effect=fail_second), pytest.raises(ValueError):
        service.confirm(*args, preview)
    assert m.AuditEntry.objects.count() == count
    assert set(course["enrollments"][0].marks.values_list("value", "source")) == {(D(8), "entered")}


def test_proportional_http_preview_confirm_and_token_scope(course, client):
    args = scope(course)
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{args[1]}/sections/{args[2]}/students/{course['enrollments'][0].pk}/proportional-marks/"
    assert client.get(root).status_code == 200
    response = client.post(root, {"earned": "60", "maximum": "100", "assessment": ""})
    assert response.status_code == 200 and response.context["token"]
    token = response.context["token"]
    assert client.post(root, {"action": "confirm", "preview": token + "bad"}).context[
        "import_error"
    ]
    assert client.post(root, {"action": "confirm", "preview": token}).status_code == 302
    html = client.get(f"/courses/{args[1]}/sections/{args[2]}/").content.decode()
    assert "estimated_response_" not in html  # Both questions are manual in this fixture.
    assert "تقدير من الدرجة الإجمالية" in html or "Overall-score estimate" in html


def test_actual_import_same_value_replaces_estimate_source(course):
    service = ProportionalService()
    args = scope(course)
    service.confirm(*args, service.preview(*args, score(course)))
    from services.marks_import import MarksImportService

    question = course["questions"][0]
    importer = MarksImportService()
    preview = importer.preview(
        *args,
        "marks.csv",
        f"student_number,question_id,mark_or_response\nS1,{question.pk},6\n".encode(),
    )
    assert len(preview) == 1
    importer.confirm(*args, preview)
    assert course["enrollments"][0].marks.get(question=question).source == "entered"


def test_actual_import_rejects_source_change_even_when_numeric_value_is_unchanged(course):
    from services.marks_import import MarksImportService

    args = scope(course)
    question = course["questions"][0]
    importer = MarksImportService()
    preview = importer.preview(
        *args,
        "marks.csv",
        f"student_number,question_id,mark_or_response\nS1,{question.pk},6\n".encode(),
    )
    service = ProportionalService()
    service.confirm(*args, service.preview(*args, score(course, "80")))
    with pytest.raises(ValueError):
        importer.confirm(*args, preview)
    mark = course["enrollments"][0].marks.get(question=question)
    assert (mark.value, mark.source) == (D(8), "overall")


def test_assessment_only_and_excluded_status_preserved(course):
    enrollment = course["enrollments"][0]
    enrollment.status = "withdrawn"
    enrollment.grade_override = True
    enrollment.save()
    service = ProportionalService()
    args = scope(course)
    command = score(course, assessment=course["questions"][0].assessment_id)
    preview = service.preview(*args, command)
    assert len(preview["changes"]) == 1
    service.confirm(*args, preview)
    enrollment.refresh_from_db()
    assert enrollment.status == "withdrawn" and enrollment.grade_override
    assert compute(service.snapshot(args[1]))[0].sections[args[2]].actual is None


def test_forged_estimate_value_rejected(course):
    service = ProportionalService()
    preview = deepcopy(service.preview(*scope(course), score(course)))
    preview["changes"][0]["value"] = "999"
    with pytest.raises(ValueError):
        service.confirm(*scope(course), preview)


def test_three_clos_receive_sixty_percent_without_double_counting(course):
    for code, domain in (("2.1", "skills"), ("3.1", "values")):
        outcome = m.Outcome.objects.create(
            offering=course["offering"],
            code=code,
            statement="مخرج تجريبي",
            domain=domain,
            program_code=code,
            target=Decimal(70),
        )
        for question in course["questions"][:2]:
            m.QuestionOutcomeLink.objects.create(question=question, outcome=outcome)
    service = ProportionalService()
    args = scope(course)
    service.confirm(*args, service.preview(*args, score(course)))
    snapshot = service.snapshot(args[1])
    assert [row.sections[args[2]].actual for row in compute(snapshot)] == [D(60)] * 3
    from domain.marking import exam_total

    group = service.group(snapshot, args[2])
    assert exam_total(group.learners[0], group.items) == D(12)


def test_blank_estimated_mcq_input_retains_estimate_when_other_marks_saved(course, client):
    question = course["questions"][0]
    question.answer_key = "A"
    question.save()
    service = ProportionalService()
    args = scope(course)
    service.confirm(*args, service.preview(*args, score(course)))
    client.force_login(course["users"]["instructor"])
    page_url = f"/courses/{args[1]}/sections/{args[2]}/"
    page = client.get(page_url)
    student_id = course["enrollments"][0].pk
    assert f'name="estimated_response_{student_id}_{question.pk}"' in page.content.decode()
    response = client.post(
        page_url + "marks/",
        {
            "revision": page.context["section_revision"],
            f"estimated_response_{student_id}_{question.pk}": "",
            f"mark_{student_id}_{course['questions'][1].pk}": "7",
        },
    )
    assert response.status_code == 302
    mark = course["enrollments"][0].marks.get(question=question)
    assert (mark.value, mark.source) == (D(6), "overall")
