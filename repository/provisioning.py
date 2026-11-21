"""Operator-only setup and reproducible bulk fixtures; no public HTTP interface."""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from . import models as m


class ProvisionRepository:
    """Bootstrap infrastructure for FR2, FR5, FR8, and NFR1-2 validation."""

    def assignment_choices(self) -> dict:
        """Active coordinator/instructor accounts for authorized subject setup."""
        users = get_user_model().objects.filter(is_active=True)
        return {
            key: list(users.filter(loms_role__role=role).values("id", "username"))
            for key, role in (("coordinators", "coordinator"), ("instructors", "instructor"))
        }

    @transaction.atomic
    def user(
        self, username: str, roles: str | tuple[str, ...], password: str, *, full_name: str = ""
    ) -> int:
        """Create a staff user and all their roles in one transaction."""
        roles = (roles,) if isinstance(roles, str) else roles
        assigned = set(roles)
        if not assigned or not assigned <= dict(m.ROLE_CHOICES).keys():
            raise ValueError("Unknown role")
        if len(assigned) > 1 and assigned != {"instructor", "coordinator"}:
            raise ValueError("Only instructor and coordinator may be combined")
        first_name, _, last_name = full_name.strip().partition(" ")
        user = get_user_model()(username=username, first_name=first_name, last_name=last_name)
        validate_password(password, user)
        user.set_password(password)
        user.full_clean()
        user.save()
        m.UserRole.objects.bulk_create(
            [m.UserRole(user=user, role=role) for role in sorted(assigned)]
        )
        return user.pk

    @transaction.atomic
    def offering(self, values: dict, section_assignments: dict[str, str]) -> int:
        """Create an offering and explicitly assigned sections, never choose counts."""
        # Lock staff in primary-key order before inserting any course assignments.
        # Account role/status edits take the same user locks before course locks.
        usernames = {values["coordinator"], *section_assignments.values()}
        users = {
            user.username: user
            for user in get_user_model()
            .objects.select_for_update(no_key=True)
            .filter(username__in=usernames)
            .order_by("pk")
        }
        validate_staff(users, values["coordinator"], section_assignments)
        coordinator = users[values.pop("coordinator")]
        hijri_date = values.pop("hijri_date", "")
        offering = m.CourseOffering(coordinator=coordinator, **values)
        offering.full_clean()
        offering.save()
        m.Report.objects.create(offering=offering, hijri_date=hijri_date)
        for number, username in section_assignments.items():
            instructor = users[username]
            section = m.Section(offering=offering, number=number, instructor=instructor)
            section.full_clean()
            section.save()
        return offering.id

    @transaction.atomic
    def seed(self, sections: int, students: int, password: str) -> int:
        """Bulk deterministic demo with audited targets, links, marks, and grades."""
        if sections < 1 or students < sections:
            raise ValueError("Require at least one student per section")
        users = {role: self.user(role, role, password) for role, _ in m.ROLE_CHOICES}
        offering = m.CourseOffering.objects.create(
            course_code="3020 سنة", hijri_year=1447, semester=1, coordinator_id=users["coordinator"]
        )
        report = m.Report.objects.create(offering=offering, hijri_date="1447-09-15")
        seed_narratives(report)
        audits = []
        objectives = seed_outcomes(offering, users, audits)
        counter = 0
        for index in range(sections):
            section = m.Section.objects.create(
                offering=offering, number=str(index + 1), instructor_id=users["instructor"]
            )
            questions = seed_questions(section, objectives, audits)
            count = students // sections + int(index < students % sections)
            enrollments = seed_enrollments(section, count, counter)
            marks = seed_marks(enrollments, questions, counter)
            audits.extend(seed_grade_audits(section, enrollments))
            audits.extend(seed_mark_audits(section, marks))
            counter += count
        m.AuditEntry.objects.bulk_create(audits, batch_size=500)
        return offering.id


def seed_narratives(report: m.Report) -> None:
    """Populate the same four report narratives for deterministic fixture output."""
    for kind, text in {
        "results": "تظهر النتائج حاجة إلى زيادة التدريب على التطبيق.",
        "recommendations": "تقديم أنشطة مراجعة مرتبطة بالمخرجات.",
        "topics": "تمت تغطية جميع الموضوعات.",
        "plan": "تطوير أسئلة التقييم ومراجعة أثرها في الفصل القادم.",
    }.items():
        m.NarrativeSection.objects.create(report=report, kind=kind, text=text)


def seed_outcomes(offering: m.CourseOffering, users: dict, audits: list) -> list:
    """Create the three shared outcomes and their initial target audit records."""
    objectives = []
    audits = []
    for i, (domain, _) in enumerate(m.DOMAIN_CHOICES, 1):
        outcome = m.Outcome.objects.create(
            offering=offering,
            code=f"{i}.1",
            statement=f"تحليل وتطبيق مفاهيم المقرر في المجال {i}",
            domain=domain,
            program_code=f"P{i}",
            target=Decimal(80),
            measurement_comment="تدعم خطة التطوير رفع مستوى التحصيل في هذا المخرج.",
        )
        objectives.append(outcome)
        audits.append(
            m.AuditEntry(
                offering=offering,
                user_id=users["coordinator"],
                entity="outcome",
                entity_id=outcome.id,
                field="target",
                previous=None,
                current="80",
            )
        )
    return objectives


def seed_questions(section: m.Section, objectives: list, audits: list) -> list:
    """Create the two required examinations and their audited many-to-many links."""
    offering = section.offering
    instructor_id = section.instructor_id
    questions = []
    for kind in ("midterm", "final"):
        assessment = m.Assessment.objects.create(section=section, kind=kind)
        for qi, outcome in enumerate(objectives):
            question = m.Question.objects.create(
                assessment=assessment, number=str(qi + 1), max_mark=Decimal(10)
            )
            linked = [outcome] if qi != 0 else objectives[:2]
            m.QuestionOutcomeLink.objects.bulk_create(
                [m.QuestionOutcomeLink(question=question, outcome=o) for o in linked]
            )
            questions.append(question)
            audits.append(
                m.AuditEntry(
                    offering=offering,
                    user_id=instructor_id,
                    entity="question",
                    entity_id=question.id,
                    field="links",
                    previous=[],
                    current=[o.id for o in linked],
                )
            )
    return questions


def seed_enrollments(section: m.Section, count: int, counter: int) -> list:
    """Bulk-create sequential fictional identities and their active enrollments."""
    people = [
        m.Student(number=f"DEMO-{counter + i + 1:05}", name=f"طالب تجريبي {counter + i + 1}")
        for i in range(count)
    ]
    m.Student.objects.bulk_create(people)
    enrollments = [
        m.Enrollment(section=section, student=s, status="active", letter_grade="C") for s in people
    ]
    m.Enrollment.objects.bulk_create(enrollments)
    return enrollments


def seed_marks(enrollments: list, questions: list, counter: int) -> list:
    """Bulk-create reproducible marks without changing numeric or creation order."""
    marks = [
        m.Mark(enrollment=e, question=q, value=Decimal(6 + ((counter + i) % 3)))
        for i, e in enumerate(enrollments)
        for q in questions
    ]
    m.Mark.objects.bulk_create(marks)
    return marks


def seed_grade_audits(section: m.Section, enrollments: list) -> list:
    """Record the initial letter grade for every fictional enrollment."""
    offering = section.offering
    instructor_id = section.instructor_id
    audits = []
    audits.extend(
        m.AuditEntry(
            offering=offering,
            user_id=instructor_id,
            entity="enrollment",
            entity_id=e.id,
            field="letter_grade",
            previous="",
            current="C",
        )
        for e in enrollments
    )
    return audits


def seed_mark_audits(section: m.Section, marks: list) -> list:
    """Record every fictional numeric mark for the existing retention/audit tests."""
    offering = section.offering
    instructor_id = section.instructor_id
    audits = []
    audits.extend(
        m.AuditEntry(
            offering=offering,
            user_id=instructor_id,
            entity="mark",
            entity_id=mark.id,
            field="value",
            previous=None,
            current=str(mark.value),
        )
        for mark in marks
    )
    return audits


def validate_staff(users: dict, coordinator: str, section_assignments: dict) -> None:
    """Require active, correctly assigned roles after staff locks have been acquired."""
    roles = set(
        m.UserRole.objects.filter(user_id__in=[u.pk for u in users.values()]).values_list(
            "user_id", "role"
        )
    )
    required = [(coordinator, "coordinator")]
    required.extend((name, "instructor") for name in section_assignments.values())
    for username, role in required:
        user = users.get(username)
        if user is None or not user.is_active or (user.pk, role) not in roles:
            raise ValueError("اختر أعضاء هيئة تدريس نشطين بالأدوار المطلوبة.")
