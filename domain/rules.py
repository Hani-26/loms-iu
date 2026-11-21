"""Authorization and submission/state invariants; no framework imports."""

from dataclasses import dataclass

from .calculation import EXCLUDED, GRADES, compute
from .objects import Actor, Group, ReportState, Role, Snapshot


class AccessDenied(PermissionError):
    """The caller is not authorized for this operation."""


class RuleViolation(ValueError):
    """User-correctable domain or workflow error."""


def require_role(actor: Actor, *roles: str) -> None:
    """Enforce role at the application boundary, including non-HTTP callers."""
    if not any(actor.has_role(role) for role in roles):
        raise AccessDenied("ليس لديك صلاحية لهذه العملية")


def authorize(actor: Actor, snapshot: Snapshot, section_id: int | None = None) -> None:
    """FR3-4 / NFR9 scope; coordinators are assigned per offering."""
    if actor.role in (Role.ADMINISTRATOR, Role.HEAD, Role.REVIEWER):
        return
    if actor.role == Role.COORDINATOR and snapshot.coordinator_id == actor.id:
        return
    if actor.role == Role.INSTRUCTOR:
        groups = [g for g in snapshot.groups if g.instructor_id == actor.id]
        if groups and (section_id is None or any(g.id == section_id for g in groups)):
            return
    raise AccessDenied("لا يمكنك فتح هذا المقرر أو هذه الشعبة")


def editable(snapshot: Snapshot) -> None:
    """Approved and course-submitted data cannot change (FR23)."""
    if snapshot.state in (ReportState.APPROVED, ReportState.COURSE_SUBMITTED):
        raise RuleViolation(
            "التقرير مقفل أو مقدم للاعتماد؛ يلزم إعادة الفتح بواسطة المسؤول بعد الاعتماد"
        )


@dataclass(frozen=True)
class SubmissionIssue:
    """A validation message and the location where it can be addressed."""

    message: str
    section_id: int | None = None
    outcome_id: int | None = None
    question_id: int | None = None
    learner_id: int | None = None
    destination: str = ""


def section_issues(group: Group) -> list[SubmissionIssue]:
    """Identify the section, question, or learner requiring attention."""
    prefix = f"الشعبة {group.number}"
    issues = []
    if not any(s.marks for s in group.learners):
        issues.append(
            SubmissionIssue(f"{prefix}: لا توجد درجات محفوظة", group.id, destination="marks")
        )
    kinds = {a["kind"] for a in group.assessments}
    if not {"midterm", "final"} <= kinds:
        issues.append(
            SubmissionIssue(
                f"{prefix}: يجب إنشاء الاختبار النصفي والنهائي", group.id, destination="assessment"
            )
        )
    if any(not any(q.assessment_id == a["id"] for q in group.items) for a in group.assessments):
        issues.append(
            SubmissionIssue(f"{prefix}: اختبار دون أسئلة", group.id, destination="questions")
        )
    for question in group.items:
        if not question.outcome_ids:
            issues.append(
                SubmissionIssue(
                    f"{prefix}: السؤال {question.number} دون مخرج",
                    group.id,
                    question_id=question.id,
                    destination="questions",
                )
            )
    for learner in group.learners:
        if learner.status not in EXCLUDED and any(q.id not in learner.marks for q in group.items):
            issues.append(
                SubmissionIssue(
                    f"{prefix}: درجات الطالب {learner.number} غير مكتملة",
                    group.id,
                    learner_id=learner.id,
                    destination="marks",
                )
            )
        if learner.status == "active" and learner.letter_grade not in GRADES:
            issues.append(
                SubmissionIssue(
                    f"{prefix}: تقدير الطالب {learner.number} مفقود",
                    group.id,
                    learner_id=learner.id,
                    destination="grades",
                )
            )
    return issues


def section_blockers(group: Group) -> list[str]:
    """Return section validation messages for workflow callers."""
    return [issue.message for issue in section_issues(group)]


def submission_issues(
    snapshot: Snapshot, require_submitted: bool = True, results: tuple | None = None
) -> list[SubmissionIssue]:
    """Identify every course submission issue and its destination."""
    issues = []
    if not snapshot.groups:
        issues.append(SubmissionIssue("لا توجد شعب", destination="sections"))
    if not snapshot.objectives:
        issues.append(SubmissionIssue("لا توجد مخرجات تعلم", destination="outcomes"))
    for group in snapshot.groups:
        issues.extend(section_issues(group))
        if require_submitted and not group.submitted:
            issues.append(
                SubmissionIssue(
                    f"الشعبة {group.number}: لم تقدم بعد", group.id, destination="submit"
                )
            )
    for result in compute(snapshot) if results is None else results:
        outcome = result.objective
        for group in snapshot.groups:
            for reason in result.sections[group.id].reasons:
                destination = "questions"
                if "درجات مفقودة" in reason:
                    destination = "marks"
                elif "لا يوجد طالب مشمول" in reason:
                    destination = "roster"
                issues.append(
                    SubmissionIssue(
                        f"{reason}؛ المخرج {outcome.code}", group.id, destination=destination
                    )
                )
        if result.actual is None:
            issues.append(
                SubmissionIssue(
                    f"المخرج {outcome.code}: لا يوجد مستوى فعلي للمقرر",
                    outcome_id=outcome.id,
                    destination="outcomes",
                )
            )
        elif not result.achieved and not outcome.measurement_comment.strip():
            issues.append(
                SubmissionIssue(
                    f"المخرج {outcome.code}: تعليق القياس مفقود (أقل من المستهدف)",
                    outcome_id=outcome.id,
                    destination="comment",
                )
            )
    return issues


def submission_blockers(snapshot: Snapshot, require_submitted: bool = True) -> list[str]:
    """Return course validation messages for workflow callers."""
    return [issue.message for issue in submission_issues(snapshot, require_submitted)]


def transition(state: str, event: str, role: str, reason: str = "") -> str:
    """The only valid report transitions, FR21-23."""
    rules = {
        ("draft", "submit_section"): (Role.INSTRUCTOR, "section_submitted"),
        ("section_submitted", "submit_section"): (Role.INSTRUCTOR, "section_submitted"),
        ("section_submitted", "submit_course"): (Role.COORDINATOR, "course_submitted"),
        ("course_submitted", "approve"): (Role.HEAD, "approved"),
        ("approved", "reopen"): (Role.ADMINISTRATOR, "draft"),
    }
    match = rules.get((state, event))
    if not match or match[0] != role:
        raise RuleViolation("انتقال حالة التقرير غير مسموح")
    if event == "reopen" and not reason.strip():
        raise RuleViolation("سبب وتفويض إعادة الفتح مطلوبان")
    return match[1]
