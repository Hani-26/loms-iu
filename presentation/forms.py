"""Arabic input validation and widgets; domain services enforce final invariants."""

from django import forms
from domain.objects import FACULTY_FIELDS
from decimal import Decimal
from .i18n import label
from hijridate import Gregorian, ummalqura

DOMAINS = [
    ("knowledge", "المعرفة والفهم"),
    ("skills", "المهارات"),
    ("values", "القيم والاستقلالية والمسؤولية"),
]
ASSESSMENTS = [
    ("midterm", "اختبار نصفي"),
    ("final", "اختبار نهائي"),
    ("quiz", "اختبار قصير"),
    ("assignment", "واجب"),
    ("oral", "تقييم شفهي"),
]


class ArabicForm(forms.Form):
    """Consistent accessible Bootstrap styling for all inputs."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if field.label:
                field.label = label(field.label)
            if isinstance(field, forms.ChoiceField):
                field.choices = [(value, label(text)) for value, text in field.choices]
            field.widget.attrs["class"] = (
                "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            )


class OutcomeForm(ArabicForm):
    """FR7 required outcome fields plus FR20 measurement comment."""

    id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    code = forms.CharField(label="رمز المخرج", max_length=30)
    statement = forms.CharField(label="نص المخرج", widget=forms.Textarea(attrs={"rows": 2}))
    domain = forms.ChoiceField(label="المجال", choices=DOMAINS)
    program_code = forms.CharField(label="رمز مخرج البرنامج", max_length=30)
    target = forms.DecimalField(label="المستهدف %", min_value=0, max_value=100, decimal_places=2)
    measurement_comment = forms.CharField(
        label="تعليق القياس (مطلوب عند عدم تحقق المستهدف)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args: object, domains: list = (), **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        from django.utils.translation import get_language

        key = "name_en" if (get_language() or "ar").startswith("en") else "name_ar"
        if domains:
            self.fields["domain"].choices = [(d["code"], d[key]) for d in domains]


class NarrativeForm(ArabicForm):
    """FR19 narrative sections and faculty report details."""

    results = forms.CharField(
        label="التعليق على نتائج الطلاب", required=False, widget=forms.Textarea(attrs={"rows": 3})
    )
    recommendations = forms.CharField(
        label="التوصيات", required=False, widget=forms.Textarea(attrs={"rows": 3})
    )
    topics = forms.CharField(
        label="الموضوعات التي لم تغط", required=False, widget=forms.Textarea(attrs={"rows": 3})
    )
    plan = forms.CharField(
        label="خطة التطوير", required=False, widget=forms.Textarea(attrs={"rows": 3})
    )

    def __init__(self, *args, **kwargs) -> None:
        """Expose the editable fields of the faculty template."""
        super().__init__(*args, **kwargs)
        for key, (arabic, _, limit) in FACULTY_FIELDS.items():
            widget = forms.Textarea(attrs={"rows": 2}) if limit > 200 else forms.TextInput()
            widget.attrs["class"] = "form-control"
            self.fields[key] = forms.CharField(
                label=label(arabic), required=False, max_length=limit, widget=widget
            )


class AssessmentForm(ArabicForm):
    """FR10 required and optional assessments."""

    kind = forms.ChoiceField(label="نوع التقييم", choices=ASSESSMENTS)


class QuestionForm(ArabicForm):
    """FR11-13 atomic question and outcome-link editor."""

    id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    assessment_id = forms.TypedChoiceField(label="التقييم", coerce=int)
    number = forms.CharField(label="رقم السؤال", max_length=30)
    max_mark = forms.DecimalField(
        label="الدرجة القصوى", min_value=Decimal("0.01"), max_digits=8, decimal_places=2
    )
    outcome_ids = forms.TypedMultipleChoiceField(
        label="المخرجات (اختر واحداً على الأقل)", coerce=int
    )
    answer_key = forms.CharField(
        label="مفتاح الاختيار من متعدد؛ اتركه فارغاً للتصحيح اليدوي", max_length=100, required=False
    )

    def __init__(
        self, *args: object, assessments: tuple = (), outcomes: tuple = (), **kwargs: object
    ) -> None:
        super().__init__(*args, **kwargs)
        names = dict(ASSESSMENTS)
        self.fields["assessment_id"].choices = [
            (a["id"], f"{label(names[a['kind']])} #{a['id']}") for a in assessments
        ]
        self.fields["outcome_ids"].choices = [(o.id, o.code) for o in outcomes]


class RosterForm(ArabicForm):
    """NFR10 strict uploaded roster file."""

    file = forms.FileField(
        label="قائمة الطلاب CSV أو XLSX", widget=forms.FileInput(attrs={"accept": ".csv,.xlsx"})
    )


class ReopenForm(ArabicForm):
    """FR23 records the authorization and reason rather than an unaudited toggle."""

    reason = forms.CharField(
        label="سبب إعادة الفتح ومرجع التفويض", widget=forms.Textarea(attrs={"rows": 3})
    )


class SubjectForm(ArabicForm):
    """Offering identity and coordinator for the requested subject creation screen."""

    course_code = forms.CharField(label="اسم المادة / رمز المقرر", max_length=50)
    hijri_year = forms.TypedChoiceField(
        label="العام الهجري",
        coerce=int,
        choices=[
            ("", "اختر السنة"),
            *(
                (year, str(year))
                for year in range(
                    Gregorian(1970, 1, 1).to_hijri().year, ummalqura.HIJRI_RANGE[1][0] + 1
                )
            ),
        ],
    )
    semester = forms.TypedChoiceField(
        label="الفصل", coerce=int, choices=[("", "اختر الفصل"), (1, "1"), (2, "2"), (3, "3")]
    )
    coordinator = forms.ChoiceField(label="منسق المقرر")

    def __init__(self, *args: object, coordinators: list = (), **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self.fields["coordinator"].choices = [(u["username"], u["username"]) for u in coordinators]


class SectionAssignmentForm(ArabicForm):
    """One explicit department-selected section assignment."""

    number = forms.CharField(label="رقم الشعبة", max_length=30)
    instructor = forms.ChoiceField(label="مدرس الشعبة")

    def __init__(self, *args: object, instructors: list = (), **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self.fields["instructor"].choices = [(u["username"], u["username"]) for u in instructors]


SectionFormSet = forms.formset_factory(
    SectionAssignmentForm,
    extra=0,
    min_num=1,
    validate_min=True,
    can_delete=True,
    max_num=1000,
    validate_max=True,
)


class ImprovementForm(ArabicForm):
    """Capture an action, accountable owner and follow-up date."""

    action = forms.CharField(
        label="إجراء التحسين", max_length=2000, widget=forms.Textarea(attrs={"rows": 3})
    )
    owner = forms.CharField(label="مسؤول التنفيذ", max_length=160)
    follow_up = forms.DateField(
        label="تاريخ المتابعة (ميلادي)", widget=forms.DateInput(attrs={"type": "date"})
    )


class StudentForm(ArabicForm):
    """Manual roster entry preserves student IDs as text."""

    number = forms.CharField(label="الرقم الجامعي", max_length=40)
    name = forms.CharField(label="اسم الطالب", max_length=200)
    status = forms.ChoiceField(
        label="حالة الطالب",
        initial="active",
        choices=[
            ("active", "منتظم"),
            ("withdrawn", "منسحب"),
            ("denied", "محروم"),
            ("incomplete", "غير مكتمل"),
            ("continuing", "مستمر"),
        ],
    )


class StudentStatusForm(ArabicForm):
    """Change one enrollment status while retaining its marks."""

    status = forms.ChoiceField(
        label="حالة الطالب",
        choices=[
            ("active", "منتظم"),
            ("withdrawn", "منسحب"),
            ("denied", "محروم"),
            ("incomplete", "غير مكتمل"),
            ("continuing", "مستمر"),
        ],
    )
    revision = forms.CharField(widget=forms.HiddenInput)
