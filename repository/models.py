"""Database schema for FR2-24 and NFR8; all mutations use repository services."""

from django.conf import settings
from django.db import models
from django.db.models import Q

ROLE_CHOICES = [
    (x, x)
    for x in ("administrator", "coordinator", "instructor", "department_head", "quality_reviewer")
]
STATUS_CHOICES = [(x, x) for x in ("active", "withdrawn", "denied", "incomplete", "continuing")]
DOMAIN_CHOICES = [
    ("knowledge", "المعرفة والفهم"),
    ("skills", "المهارات"),
    ("values", "القيم والاستقلالية والمسؤولية"),
]
KIND_CHOICES = [
    ("midterm", "نصفي"),
    ("final", "نهائي"),
    ("quiz", "قصير"),
    ("assignment", "واجب"),
    ("oral", "شفهي"),
]
GRADE_CHOICES = [(x, x) for x in ("A+", "A", "B+", "B", "C+", "C", "D+", "D", "F")]
STATE_CHOICES = [
    ("draft", "مسودة"),
    ("section_submitted", "شعبة مقدمة"),
    ("course_submitted", "مقدم للاعتماد"),
    ("approved", "معتمد ومقفل"),
]
NARRATIVE_CHOICES = [
    ("results", "التعليق على نتائج الطلاب"),
    ("recommendations", "التوصيات"),
    ("topics", "الموضوعات التي لم تغط"),
    ("plan", "خطة التطوير"),
]


NARRATIVE_CHOICES += [
    (key, key)
    for key in (
        "course_title",
        "academic_department",
        "academic_program",
        "delivery_location",
        "topics_reason",
        "topics_impact",
        "topics_action",
        "plan_actions",
        "plan_support",
    )
]


class UserRole(models.Model):
    """FR2 role attached to Django's standard User; never a student account."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loms_role"
    )
    role = models.CharField(max_length=24, choices=ROLE_CHOICES)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(role__in=[x[0] for x in ROLE_CHOICES]), name="valid_role"
            ),
            models.UniqueConstraint(fields=("user", "role"), name="unique_user_role"),
        ]


class CourseOffering(models.Model):
    """FR5 offering identity and assigned coordinator."""

    course_code = models.CharField(max_length=50)
    hijri_year = models.PositiveSmallIntegerField()
    semester = models.PositiveSmallIntegerField()
    trashed_at = models.DateTimeField(null=True, blank=True)
    coordinator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="coordinated_offerings"
    )

    class Meta:
        ordering = ["-hijri_year", "-semester", "course_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["course_code", "hijri_year", "semester"], name="offering_identity"
            ),
            models.CheckConstraint(
                condition=Q(hijri_year__gte=1) & Q(semester__gte=1), name="offering_positive_period"
            ),
        ]


class Section(models.Model):
    """FR8 section and instructor assignment; no artificial section-count limit."""

    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name="sections")
    number = models.CharField(max_length=30)
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assigned_sections"
    )
    submitted = models.BooleanField(default=False)

    class Meta:
        ordering = ["number", "id"]
        constraints = [
            models.UniqueConstraint(fields=["offering", "number"], name="section_identity")
        ]


class Student(models.Model):
    """Roster identity; intentionally has no authentication relationship."""

    number = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)


class Enrollment(models.Model):
    """FR9 per-offering status and FR18 final letter grade."""

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="active")
    letter_grade = models.CharField(max_length=2, choices=GRADE_CHOICES, blank=True)
    grade_override = models.BooleanField(default=False)

    class Meta:
        ordering = ["student__number"]
        constraints = [
            models.UniqueConstraint(fields=["section", "student"], name="enrollment_identity"),
            models.CheckConstraint(
                condition=Q(status__in=[x[0] for x in STATUS_CHOICES]), name="valid_status"
            ),
            models.CheckConstraint(
                condition=Q(letter_grade__in=["", *[x[0] for x in GRADE_CHOICES]]),
                name="valid_grade",
            ),
        ]


class OutcomeCategory(models.Model):
    """User-requested additional outcome domains; the three original domains remain."""

    code = models.CharField(max_length=12, primary_key=True)
    name_ar = models.CharField(max_length=120, unique=True)
    name_en = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name_ar"]


class Outcome(models.Model):
    """FR6-7 shared outcome with persisted SRS 5.2 postcondition."""

    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name="outcomes")
    code = models.CharField(max_length=30)
    statement = models.TextField()
    domain = models.CharField(max_length=12)
    program_code = models.CharField(max_length=30)
    target = models.DecimalField(max_digits=5, decimal_places=2)
    actual = models.DecimalField(max_digits=3, decimal_places=0, null=True, blank=True)
    achieved = models.BooleanField(null=True, blank=True)
    measurement_comment = models.TextField(blank=True)

    class Meta:
        ordering = ["domain", "code"]
        constraints = [
            models.UniqueConstraint(fields=["offering", "code"], name="outcome_identity"),
            models.CheckConstraint(
                condition=Q(target__gte=0) & Q(target__lte=100), name="target_percent"
            ),
        ]


class Assessment(models.Model):
    """FR10 assessment; one midterm/final and any optional assessment instances."""

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="assessments")
    kind = models.CharField(max_length=12, choices=KIND_CHOICES)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=[x[0] for x in KIND_CHOICES]), name="valid_assessment_kind"
            ),
            models.UniqueConstraint(
                fields=["section", "kind"],
                condition=Q(kind__in=["midterm", "final"]),
                name="one_required_exam",
            ),
        ]


class Question(models.Model):
    """FR11-15 maximum and optional MCQ key; blank key denotes manual marking."""

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    number = models.CharField(max_length=30)
    max_mark = models.DecimalField(max_digits=8, decimal_places=2)
    answer_key = models.CharField(max_length=100, blank=True)
    outcomes = models.ManyToManyField(
        Outcome, through="QuestionOutcomeLink", related_name="questions"
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["assessment", "number"], name="question_identity"),
            models.CheckConstraint(condition=Q(max_mark__gt=0), name="positive_max_mark"),
        ]


class QuestionOutcomeLink(models.Model):
    """FR12 explicit many-to-many link, audited as a complete before/after set."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="links")
    outcome = models.ForeignKey(Outcome, on_delete=models.RESTRICT, related_name="links")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["question", "outcome"], name="unique_question_outcome")
        ]


class Mark(models.Model):
    """FR13-14 one numeric mark and optional stored response per question/student."""

    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="marks")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="marks")
    value = models.DecimalField(max_digits=8, decimal_places=2)
    response = models.CharField(max_length=100, blank=True)
    source = models.CharField(
        max_length=12,
        default="entered",
        choices=(("entered", "Entered"), ("overall", "Overall estimate")),
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["enrollment", "question"], name="mark_identity"),
            models.CheckConstraint(condition=Q(value__gte=0), name="nonnegative_mark"),
            models.CheckConstraint(
                condition=Q(source__in=("entered", "overall")), name="valid_mark_source"
            ),
        ]


class Report(models.Model):
    """FR21-23 report state and explicitly stored Hijri date (DR5)."""

    offering = models.OneToOneField(CourseOffering, on_delete=models.CASCADE, related_name="report")
    state = models.CharField(max_length=20, choices=STATE_CHOICES, default="draft")
    hijri_date = models.CharField(max_length=10)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(state__in=[x[0] for x in STATE_CHOICES]), name="valid_report_state"
            )
        ]


class NarrativeSection(models.Model):
    """FR19 named university report narrative sections."""

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="narratives")
    kind = models.CharField(max_length=20, choices=NARRATIVE_CHOICES)
    text = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["report", "kind"], name="narrative_identity"),
            models.CheckConstraint(
                condition=Q(kind__in=[x[0] for x in NARRATIVE_CHOICES]), name="valid_narrative_kind"
            ),
        ]


class Notification(models.Model):
    """FR17 current below-target notice; removed when condition no longer holds."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loms_notifications"
    )
    outcome = models.ForeignKey(Outcome, on_delete=models.CASCADE, related_name="notifications")
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="notifications")
    actual = models.DecimalField(max_digits=3, decimal_places=0)
    target = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "outcome", "section"], name="notice_identity"
            )
        ]


class AuditEntry(models.Model):
    """NFR8 append-only history, retained indefinitely (no purge capability)."""

    offering = models.ForeignKey(
        CourseOffering, null=True, on_delete=models.PROTECT, related_name="audit_entries"
    )
    deleted_offering_id = models.PositiveBigIntegerField(null=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="audit_entries"
    )
    time = models.DateTimeField(auto_now_add=True)
    entity = models.CharField(max_length=30)
    entity_id = models.PositiveBigIntegerField()
    field = models.CharField(max_length=30)
    previous = models.JSONField(null=True)
    current = models.JSONField(null=True)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["time", "id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(offering__isnull=False, deleted_offering_id__isnull=True)
                    | Q(offering__isnull=True, deleted_offering_id__isnull=False)
                ),
                name="audit_offering_reference",
            )
        ]


class ImprovementAction(models.Model):
    """One follow-up action for a course outcome."""

    outcome = models.OneToOneField(
        Outcome, on_delete=models.CASCADE, related_name="improvement_action"
    )
    action = models.TextField(max_length=2000)
    owner = models.CharField(max_length=160)
    follow_up = models.DateField()


class TrashAction(models.Model):
    """The latest reversible trash operation for an account."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    offering_ids = models.JSONField(default=list)
    moved_to_trash = models.BooleanField()
    occurred_at = models.DateTimeField()
