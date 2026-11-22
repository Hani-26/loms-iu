"""Immutable calculation inputs and outputs; no persistence dependencies."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum


class Role(StrEnum):
    """The five system roles in FR2; students have no role."""

    ADMINISTRATOR = "administrator"
    COORDINATOR = "coordinator"
    INSTRUCTOR = "instructor"
    HEAD = "department_head"
    REVIEWER = "quality_reviewer"


class Status(StrEnum):
    """Roster status, FR9."""

    ACTIVE = "active"
    WITHDRAWN = "withdrawn"
    DENIED = "denied"
    INCOMPLETE = "incomplete"
    CONTINUING = "continuing"


class OutcomeDomain(StrEnum):
    """Exactly the three DR1 domains."""

    KNOWLEDGE = "knowledge"
    SKILLS = "skills"
    VALUES = "values"


class AssessmentKind(StrEnum):
    """FR10 assessment kinds."""

    MIDTERM = "midterm"
    FINAL = "final"
    QUIZ = "quiz"
    ASSIGNMENT = "assignment"
    ORAL = "oral"


class ReportState(StrEnum):
    """FR21-23 report workflow states."""

    DRAFT = "draft"
    SECTION_SUBMITTED = "section_submitted"
    COURSE_SUBMITTED = "course_submitted"
    APPROVED = "approved"


@dataclass(frozen=True)
class Actor:
    """Authenticated service caller identity."""

    id: int
    role: str
    additional_roles: tuple[str, ...] = ()

    def has_role(self, role: str) -> bool:
        """Check membership in this account's assigned roles."""
        return role == self.role or role in self.additional_roles


@dataclass(frozen=True)
class Learner:
    """One enrollment, including its per-question marks."""

    id: int
    number: str
    name: str
    status: str
    letter_grade: str = ""
    marks: dict[int, Decimal] = field(default_factory=dict)
    responses: dict[int, str] = field(default_factory=dict)
    grade_override: bool = False
    estimated_marks: tuple[int, ...] = ()

    def has_marks_for(self, items: tuple[Item, ...]) -> bool:
        """Distinguish an explicit zero from a missing configured question mark."""
        return all(item.id in self.marks for item in items)


@dataclass(frozen=True)
class Item:
    """One question; a shared mark contributes fully to each linked outcome."""

    id: int
    assessment_id: int
    number: str
    max_mark: Decimal
    outcome_ids: tuple[int, ...]
    answer_key: str = ""


@dataclass(frozen=True)
class Group:
    """Section snapshot, detached from Django."""

    id: int
    number: str
    instructor_id: int
    submitted: bool
    learners: tuple[Learner, ...]
    items: tuple[Item, ...]
    assessments: tuple[dict, ...] = ()

    def learner(self, enrollment_id: int) -> Learner | None:
        """Find an enrollment within this already-authorized detached section."""
        return next((learner for learner in self.learners if learner.id == enrollment_id), None)

    def question(self, question_id: int | None) -> Item | None:
        """Find a question within this section without consulting storage."""
        return next((item for item in self.items if item.id == question_id), None)

    def assessment_kinds(self) -> dict[int, str]:
        """Index this section's assessment kinds using their persisted identities."""
        return {assessment["id"]: assessment["kind"] for assessment in self.assessments}


@dataclass(frozen=True)
class Objective:
    """Shared offering-level outcome and measurement comment."""

    id: int
    code: str
    statement: str
    domain: str
    program_code: str
    target: Decimal
    measurement_comment: str = ""


@dataclass(frozen=True)
class Snapshot:
    """Entire offering graph loaded in bounded database queries."""

    id: int
    course_code: str
    hijri_year: int
    semester: int
    coordinator_id: int
    state: str
    hijri_date: str
    groups: tuple[Group, ...]
    objectives: tuple[Objective, ...]
    narratives: dict[str, str]

    def outcome(self, outcome_id: int) -> Objective | None:
        """Resolve a shared outcome within this detached offering."""
        return next((row for row in self.objectives if row.id == outcome_id), None)

    def is_empty_draft(self) -> bool:
        """Allow setup reuse only before outcomes or assessments exist in a draft."""
        return (
            self.state == "draft"
            and not self.objectives
            and not any(group.assessments for group in self.groups)
        )


@dataclass(frozen=True)
class Level:
    """Nullable actual level with included count and actionable diagnostics."""

    actual: Decimal | None
    count: int
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutcomeResult:
    """Section values and the weighted, rounded course outcome."""

    objective: Objective
    sections: dict[int, Level]
    actual: Decimal | None
    achieved: bool | None


@dataclass(frozen=True)
class GradeRow:
    """DR3 denominator and precision remain explicit for exports."""

    label: str
    count: int
    denominator: int
    percentage: Decimal | None


@dataclass(frozen=True)
class RosterRow:
    """Validated atomic roster-import record."""

    number: str
    name: str
    status: str


@dataclass(frozen=True)
class QuestionSpec:
    """Question creation/update command without a long argument list."""

    assessment_id: int
    number: str
    max_mark: Decimal
    outcome_ids: tuple[int, ...]
    answer_key: str = ""
    id: int | None = None


@dataclass(frozen=True)
class MarkSpec:
    """Manual mark or stored MCQ response."""

    enrollment_id: int
    question_id: int
    value: Decimal | None = None
    response: str = ""


@dataclass(frozen=True)
class GradeUpdate:
    """An existing enrollment's validated final grade and override decision."""

    learner: Learner
    letter_grade: str
    override: bool


@dataclass(frozen=True)
class OverallScore:
    """Explicit request to estimate question marks from a student's overall score."""

    enrollment_id: int
    earned: Decimal
    maximum: Decimal
    assessment_id: int | None = None


@dataclass(frozen=True)
class AuditChange:
    """One immutable audit command, keeping persistence calls cohesive."""

    entity: str
    entity_id: int
    field: str
    previous: object
    current: object
    reason: str = ""


# Optional fields printed in the faculty report.
FACULTY_FIELDS = {
    "course_title": ("اسم المقرر", "Course title", 160),
    "academic_department": ("القسم العلمي", "Academic department", 160),
    "academic_program": ("البرنامج الأكاديمي", "Academic program", 160),
    "delivery_location": ("مكان تقديم المقرر", "Course location", 100),
    "topics_reason": ("أسباب الاختلاف أو عدم التغطية", "Reason for uncovered topics", 2000),
    "topics_impact": ("مدى التأثير على مخرجات التعلم", "Impact on learning outcomes", 2000),
    "topics_action": ("الإجراءات التعويضية", "Compensatory actions", 2000),
    "plan_actions": ("الإجراءات", "Development actions", 2000),
    "plan_support": ("الدعم المطلوب", "Support required", 2000),
}
