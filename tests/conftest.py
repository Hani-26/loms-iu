"""Small complete offering fixture; production writes are tested through services."""
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from repository import models as m


@pytest.fixture(autouse=True)
def fast_test_passwords(settings):
    """Speed fixture authentication only; deployed password hashing stays unchanged."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def course(db):
    """Two sections, each with a student and both required examinations."""
    users = {}
    for role, _ in m.ROLE_CHOICES:
        user = get_user_model().objects.create_user(username=role, password="Strong!Course#1447")
        m.UserRole.objects.create(user=user, role=role)
        users[role] = user
    other = get_user_model().objects.create_user(username="other", password="Strong!Course#1447")
    m.UserRole.objects.create(user=other, role="instructor")
    users["other"] = other
    offering = m.CourseOffering.objects.create(course_code="3020", hijri_year=1447, semester=1, coordinator=users["coordinator"])
    m.Report.objects.create(offering=offering, hijri_date="1447-09-15")
    outcome = m.Outcome.objects.create(offering=offering, code="1.1", statement="فهم مصطلح الحديث", domain="knowledge", program_code="P1", target=Decimal(80))
    sections, enrollments, questions = [], [], []
    for index, instructor in enumerate((users["instructor"], other), 1):
        section = m.Section.objects.create(offering=offering, number=str(index), instructor=instructor)
        student = m.Student.objects.create(number=f"S{index}", name=f"الطالب {index}")
        enrollment = m.Enrollment.objects.create(section=section, student=student, status="active", letter_grade="A")
        sections.append(section)
        enrollments.append(enrollment)
        for kind in ("midterm", "final"):
            exam = m.Assessment.objects.create(section=section, kind=kind)
            question = m.Question.objects.create(assessment=exam, number="1", max_mark=Decimal(10))
            m.QuestionOutcomeLink.objects.create(question=question, outcome=outcome)
            m.Mark.objects.create(enrollment=enrollment, question=question, value=Decimal(8))
            questions.append(question)
    return {"users": users, "offering": offering, "outcome": outcome, "sections": sections, "enrollments": enrollments, "questions": questions}
