"""Report edit locks and allowed transitions (FR21–23)."""

from .objects import ReportState, Role, Snapshot
from .errors import RuleViolation


def editable(snapshot: Snapshot) -> None:
    """Approved and course-submitted data cannot change (FR23)."""
    if snapshot.state in (ReportState.APPROVED, ReportState.COURSE_SUBMITTED):
        raise RuleViolation(
            "التقرير مقفل أو مقدم للاعتماد؛ يلزم إعادة الفتح بواسطة المسؤول بعد الاعتماد"
        )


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
