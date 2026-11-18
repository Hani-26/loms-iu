"""Django repository: transactional persistence and bounded graph reads."""
from contextlib import contextmanager
from collections.abc import Iterator
from typing import Any
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch, Q, OuterRef, Subquery, Value, IntegerField
from django.db.models.functions import Coalesce
from . import models as m


class DjangoRepository:
    """Persistence facade; public results are IDs, dictionaries, or primitives."""

    def domains(self) -> list[dict]:
        """Return original domains plus user-added bilingual domains."""
        english = ["Knowledge and understanding", "Skills", "Values, autonomy and responsibility"]
        return [{"code": code, "name_ar": name, "name_en": en} for (code, name), en in zip(m.DOMAIN_CHOICES, english)] + list(m.OutcomeCategory.objects.values("code", "name_ar", "name_en"))

    def add_domain(self, names: dict[str, str]) -> str:
        """Persist a validated bilingual domain without renaming original choices."""
        from uuid import uuid4
        try:
            with transaction.atomic():
                domain = m.OutcomeCategory(code="d" + uuid4().hex[:11], **names)
                domain.full_clean()
                domain.save()
                return domain.code
        except (ValidationError, IntegrityError) as exc:
            raise ValueError("A domain with this Arabic or English name already exists.") from exc

    def identity(self, user_id: int) -> dict:
        """Resolve active identity from storage; never trust caller-supplied roles."""
        user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
        if user is None:
            raise PermissionError("يلزم مستخدم مسجل ونشط")
        assigned = set(m.UserRole.objects.filter(user=user).values_list("role", flat=True))
        roles = [role for role, _ in m.ROLE_CHOICES if role in assigned]
        if not roles:
            raise PermissionError("لا يوجد دور مسجل للمستخدم")
        return {"id": user.id, "role": roles[0], "additional_roles": tuple(roles[1:])}

    @contextmanager
    def locked(self, offering_id: int) -> Iterator[None]:
        """Serialize all offering writes against approval/import on PostgreSQL."""
        try:
            with transaction.atomic():
                m.CourseOffering.objects.select_for_update().get(pk=offering_id)
                yield
        except (IntegrityError, ValidationError) as exc:
            raise ValueError("بيانات غير صالحة أو مكررة؛ لم يتم حفظ أي تغيير") from exc
        except ObjectDoesNotExist as exc:
            raise ValueError("المقرر أو السجل المطلوب غير موجود") from exc

    def report_names(self, user_ids: set[int]) -> dict[int, str]:
        """Return printable names for the assigned staff on a course report."""
        users = get_user_model().objects.in_bulk(user_ids)
        return {user_id: user.get_full_name() or user.get_username() for user_id, user in users.items()}

    def offerings(self, actor: dict, filters: dict | None = None) -> list[dict]:
        """Return only authorized offering headers, using one aggregate query."""
        rows = m.CourseOffering.objects.filter(trashed_at__isnull=True).select_related("report")
        roles = {actor["role"], *actor["additional_roles"]}
        if roles == {"quality_reviewer"}:
            rows = rows.filter(report__state="approved")
        section_scope = Q()
        if not roles.intersection({"administrator", "department_head", "quality_reviewer"}):
            instructor_scope = Q(sections__instructor_id=actor["id"]) if "instructor" in roles else Q(pk__in=[])
            coordinator_scope = Q(coordinator_id=actor["id"]) if "coordinator" in roles else Q(pk__in=[])
            section_scope = instructor_scope | coordinator_scope
            rows = rows.filter(section_scope)
        filters = filters or {}
        query = filters.get("q", "").strip()
        if query:
            rows = rows.filter(Q(course_code__icontains=query) |
                Q(report__narratives__kind="course_title", report__narratives__text__icontains=query) |
                Q(sections__number__icontains=query) | Q(sections__instructor__first_name__icontains=query) |
                Q(sections__instructor__last_name__icontains=query) | Q(sections__instructor__username__icontains=query))
        for key in ("hijri_year", "semester"):
            value = filters.get(key, "")
            if value.isdigit():
                rows = rows.filter(**{key: int(value)})
        # Count independently of search joins so searching by instructor does
        # not change the course's displayed total.
        students = m.Enrollment.objects.filter(section__offering_id=OuterRef("pk"))
        if not roles.intersection({"administrator", "department_head", "quality_reviewer"}):
            if "instructor" in roles:
                scope = Q(section__instructor_id=actor["id"])
                if "coordinator" in roles:
                    scope |= Q(section__offering__coordinator_id=actor["id"])
                students = students.filter(scope)
        student_count = students.values("section__offering_id").annotate(total=Count("student_id", distinct=True)).values("total")[:1]
        return list(rows.annotate(student_count=Coalesce(Subquery(student_count), Value(0), output_field=IntegerField()), course_title=Subquery(m.NarrativeSection.objects.filter(report__offering_id=OuterRef("pk"), kind="course_title").values("text")[:1]), section_count=Count("sections", filter=section_scope, distinct=True)).values("id", "course_code", "course_title", "hijri_year", "semester", "report__state", "section_count", "student_count", "coordinator__username", "coordinator__first_name", "coordinator__last_name"))

    def instructor_dashboard(self, user_id: int) -> list[dict]:
        """Fetch assigned, non-trashed section summaries in four bounded queries."""
        sections = list(m.Section.objects.filter(instructor_id=user_id,
            offering__trashed_at__isnull=True).values("id", "number", "submitted",
            "offering_id", "offering__course_code", "offering__hijri_year",
            "offering__semester", "offering__report__state", "offering__coordinator__username",
            "offering__coordinator__first_name", "offering__coordinator__last_name"))
        ids = [row["id"] for row in sections]
        learners = {row["section_id"]: row for row in m.Enrollment.objects.filter(
            section_id__in=ids).values("section_id").annotate(students=Count("id"),
            included=Count("id", filter=~Q(status__in=["withdrawn", "denied"])))}
        questions = {row["assessment__section_id"]: row["total"] for row in
            m.Question.objects.filter(assessment__section_id__in=ids).values(
                "assessment__section_id").annotate(total=Count("id"))}
        marks = {row["enrollment__section_id"]: row["total"] for row in
            m.Mark.objects.filter(enrollment__section_id__in=ids).exclude(
                enrollment__status__in=["withdrawn", "denied"]).values(
                    "enrollment__section_id").annotate(total=Count("id"))}
        for row in sections:
            counts = learners.get(row["id"], {"students": 0, "included": 0})
            row.update(counts)
            row["questions"] = questions.get(row["id"], 0)
            row["missing_marks"] = max(0, counts["included"] * row["questions"] - marks.get(row["id"], 0))
        return sections

    def snapshot(self, offering_id: int) -> dict:
        """Load a complete course in nine queries, independent of student count."""
        enrollments = m.Enrollment.objects.select_related("student").prefetch_related("marks")
        assessments = m.Assessment.objects.prefetch_related("questions__links")
        sections = m.Section.objects.prefetch_related(Prefetch("enrollments", queryset=enrollments), Prefetch("assessments", queryset=assessments))
        offering = m.CourseOffering.objects.select_related("report").prefetch_related("outcomes", "report__narratives", Prefetch("sections", queryset=sections)).filter(pk=offering_id, trashed_at__isnull=True).first()
        if offering is None:
            raise ValueError("المقرر غير موجود")
        groups = []
        for section in offering.sections.all():
            learners = []
            for enrollment in section.enrollments.all():
                marks = list(enrollment.marks.all())
                learners.append({"id": enrollment.id, "number": enrollment.student.number, "name": enrollment.student.name, "status": enrollment.status, "letter_grade": enrollment.letter_grade, "grade_override": enrollment.grade_override, "marks": {x.question_id: x.value for x in marks}, "responses": {x.question_id: x.response for x in marks}})
            exams = list(section.assessments.all())
            items = [{"id": q.id, "assessment_id": exam.id, "number": q.number, "max_mark": q.max_mark, "answer_key": q.answer_key, "outcome_ids": tuple(link.outcome_id for link in q.links.all())} for exam in exams for q in exam.questions.all()]
            groups.append({"id": section.id, "number": section.number, "instructor_id": section.instructor_id, "submitted": section.submitted, "learners": learners, "items": items, "assessments": tuple({"id": a.id, "kind": a.kind} for a in exams)})
        objectives = [{key: getattr(o, key) for key in ("id", "code", "statement", "domain", "program_code", "target", "measurement_comment")} for o in offering.outcomes.all()]
        return {"id": offering.id, "course_code": offering.course_code, "hijri_year": offering.hijri_year, "semester": offering.semester, "coordinator_id": offering.coordinator_id, "state": offering.report.state, "hijri_date": offering.report.hijri_date, "groups": groups, "objectives": objectives, "narratives": {n.kind: n.text for n in offering.report.narratives.all()}}

    def audit(self, actor_id: int, offering_id: int, change: dict) -> None:
        """Append user/time/old/new and optional reopen reason, NFR8."""
        m.AuditEntry.objects.create(user_id=actor_id, offering_id=offering_id, **change)

    def put(self, entity: str, values: dict, identity: dict) -> tuple[int, dict | None]:
        """Create/update one allowlisted entity with model validation."""
        model = {"outcome": m.Outcome, "assessment": m.Assessment, "question": m.Question, "mark": m.Mark, "narrative": m.NarrativeSection}[entity]
        instance = model.objects.filter(**identity).first()
        previous = model.objects.filter(pk=instance.pk).values().get() if instance else None
        if instance is None:
            instance = model(**identity)
        for key, value in values.items():
            setattr(instance, key, value)
        instance.full_clean()
        instance.save()
        return instance.pk, previous

    def set_links(self, question_id: int, outcome_ids: tuple[int, ...]) -> list[int]:
        """Replace one validated nonempty link set, returning prior IDs."""
        previous = list(m.QuestionOutcomeLink.objects.filter(question_id=question_id).order_by("outcome_id").values_list("outcome_id", flat=True))
        m.QuestionOutcomeLink.objects.filter(question_id=question_id).delete()
        m.QuestionOutcomeLink.objects.bulk_create([m.QuestionOutcomeLink(question_id=question_id, outcome_id=i) for i in sorted(set(outcome_ids))])
        return previous

    def set_grade(self, enrollment_id: int, grade: str, *, override: bool = False) -> str:
        """Persist a service-validated grade and return previous value."""
        enrollment = m.Enrollment.objects.get(pk=enrollment_id)
        old = enrollment.letter_grade
        enrollment.letter_grade = grade
        enrollment.full_clean()
        enrollment.grade_override = override
        enrollment.save(update_fields=["letter_grade", "grade_override"])
        return old

    def invalidate(self, offering_id: int, section_id: int | None = None) -> None:
        """Editing invalidates affected sign-off; report state follows remaining sections."""
        sections = m.Section.objects.filter(offering_id=offering_id)
        (sections.filter(pk=section_id) if section_id else sections).update(submitted=False)
        state = "section_submitted" if sections.filter(submitted=True).exists() else "draft"
        m.Report.objects.filter(offering_id=offering_id).update(state=state)

    def set_state(self, offering_id: int, state: str, section_id: int | None = None) -> None:
        """Persist a validated state transition."""
        if section_id:
            m.Section.objects.filter(pk=section_id, offering_id=offering_id).update(submitted=True)
        if state == "draft":
            m.Section.objects.filter(offering_id=offering_id).update(submitted=False)
        m.Report.objects.filter(offering_id=offering_id).update(state=state)

    def save_results(self, offering_id: int, results: list[dict], notices: list[dict]) -> None:
        """Persist calculated postconditions and replace deduplicated current notices."""
        m.Outcome.objects.bulk_update([m.Outcome(id=r["id"], actual=r["actual"], achieved=r["achieved"]) for r in results], ["actual", "achieved"])
        m.Notification.objects.filter(section__offering_id=offering_id).delete()
        m.Notification.objects.bulk_create([m.Notification(**n) for n in notices], ignore_conflicts=True)

    def notifications(self, user_id: int, offering_id: int) -> list[dict]:
        """Return only the recipient's current notices."""
        return list(m.Notification.objects.filter(recipient_id=user_id, section__offering_id=offering_id).values("outcome__code", "section__number", "actual", "target"))

    def approved_outcome_map(self):
        """Read approved course-outcome coverage without loading student records."""
        return list(m.Outcome.objects.filter(offering__report__state="approved", offering__trashed_at__isnull=True)
                    .exclude(program_code="")
                    .order_by("program_code", "offering__course_code", "-offering__hijri_year",
                              "-offering__semester", "code")
                    .values("program_code", "code", "target", "actual", "offering_id",
                            "offering__course_code", "offering__hijri_year", "offering__semester"))


    def previous_setup_id(self, snapshot, actor):
        """Find the latest earlier approved setup the caller may access."""
        prior = m.CourseOffering.objects.filter(course_code=snapshot["course_code"], report__state="approved", trashed_at__isnull=True)
        prior = prior.filter(Q(hijri_year__lt=snapshot["hijri_year"]) |
                             Q(hijri_year=snapshot["hijri_year"], semester__lt=snapshot["semester"]))
        if actor["role"] == "coordinator":
            prior = prior.filter(coordinator_id=actor["id"])
        return prior.order_by("-hijri_year", "-semester").values_list("id", flat=True).first()


    def previous(self, identity: dict) -> dict[str, Any]:
        """FR24 nearest earlier approved offering, matched by course and outcome code."""
        prior = m.CourseOffering.objects.filter(course_code=identity["course_code"], report__state="approved", trashed_at__isnull=True).filter(Q(hijri_year__lt=identity["hijri_year"]) | Q(hijri_year=identity["hijri_year"], semester__lt=identity["semester"])).order_by("-hijri_year", "-semester").first()
        return dict(prior.outcomes.values_list("code", "actual")) if prior else {}

    def report_id(self, offering_id: int) -> int:
        """Resolve a report FK behind the repository boundary."""
        return m.Report.objects.values_list("id", flat=True).get(offering_id=offering_id)

    def set_report_date(self, offering_id: int, hijri_date: str) -> None:
        """DR5 stores Hijri text rather than an incorrectly labeled Gregorian date."""
        m.Report.objects.filter(offering_id=offering_id).update(hijri_date=hijri_date)

    def roster_section_conflicts(self, section_id: int, numbers: list[str]) -> list[str]:
        """Check duplicate course enrollment without exposing another section's roster."""
        offering_id = m.Section.objects.values_list("offering_id", flat=True).get(pk=section_id)
        return list(m.Enrollment.objects.filter(section__offering_id=offering_id,
            student__number__in=numbers).exclude(section_id=section_id).values_list("student__number", flat=True))

    def roster_name_conflicts(self, rows: list[dict]) -> list[str]:
        """Return conflicting identifiers only; do not disclose other student names."""
        existing = dict(m.Student.objects.filter(number__in=[r["number"] for r in rows]).values_list("number", "name"))
        return [r["number"] for r in rows if r["number"] in existing and existing[r["number"]] != r["name"]]

    def import_roster(self, section_id: int, rows: list[dict]) -> int:
        """Upsert supplied students atomically; omitted rows are deliberately retained."""
        section = m.Section.objects.get(pk=section_id)
        for row in rows:
            student, created = m.Student.objects.get_or_create(number=row["number"], defaults={"name": row["name"]})
            if not created and student.name != row["name"]:
                raise ValueError(f"رقم الطالب {student.number} مسجل باسم مختلف")
            if m.Enrollment.objects.filter(student=student, section__offering_id=section.offering_id).exclude(section_id=section_id).exists():
                raise ValueError(f"الطالب {student.number} مسجل في شعبة أخرى للمقرر")
            enrollment, _ = m.Enrollment.objects.get_or_create(section_id=section_id, student=student, defaults={"status": row["status"]})
            enrollment.status = row["status"]
            enrollment.full_clean()
            enrollment.save(update_fields=["status"])
        return len(rows)
    def improvement_actions(self, offering_id):
        """Read actions keyed by the course outcome ID."""
        return {row["outcome_id"]: row for row in m.ImprovementAction.objects.filter(
            outcome__offering_id=offering_id
        ).values("outcome_id", "action", "owner", "follow_up")}

    def previous_improvement_actions(self, prior_id):
        """Match prior approved actions by outcome code rather than database ID."""
        return {row["outcome__code"]: row for row in m.ImprovementAction.objects.filter(
            outcome__offering_id=prior_id, outcome__offering__report__state="approved"
        ).values("outcome__code", "outcome__actual", "action", "owner", "follow_up")}

    def save_improvement_action(self, outcome_id, values):
        """Save one validated action."""
        m.ImprovementAction.objects.update_or_create(outcome_id=outcome_id, defaults=values)

    def reopened_changes(self, offering_id: int) -> dict:
        """Return a bounded, readable summary after the latest audited reopening."""
        reopened = m.AuditEntry.objects.filter(offering_id=offering_id, entity="report", field="state", current="draft").order_by("-id").first()
        if reopened is None:
            return {"reopened": None, "changes": [], "total": 0}
        entries = m.AuditEntry.objects.filter(offering_id=offering_id, id__gt=reopened.id).select_related("user").order_by("-id")
        total = entries.count()
        rows = list(entries[:100])
        ids = {}
        for row in rows:
            ids.setdefault(row.entity, set()).add(row.entity_id)
        labels = {}
        for item in m.Enrollment.objects.filter(pk__in=ids.get("enrollment", set())).select_related("student"):
            labels[("enrollment", item.pk)] = item.student.number
        for item in m.Question.objects.filter(pk__in=ids.get("question", set())).select_related("assessment"):
            labels[("question", item.pk)] = f"{item.assessment.kind} · {item.number}"
        for item in m.Outcome.objects.filter(pk__in=ids.get("outcome", set())):
            labels[("outcome", item.pk)] = item.code
        for item in m.Section.objects.filter(pk__in=ids.get("section", set())):
            labels[("section", item.pk)] = item.number
        return {"reopened": {"time": reopened.time, "reason": reopened.reason, "user": reopened.user_id},
                "total": total, "changes": [
                    {"time": row.time, "user": row.user.get_full_name() or row.user.username,
                     "entity": row.entity, "label": labels.get((row.entity, row.entity_id), str(row.entity_id)),
                     "field": row.field, "previous": row.previous, "current": row.current}
                    for row in rows]}

    def set_enrollment_status(self, enrollment_id: int, status: str) -> None:
        """Update only the status after service scope and state validation."""
        row = m.Enrollment.objects.get(pk=enrollment_id)
        row.status = status
        row.full_clean()
        row.save(update_fields=["status"])
