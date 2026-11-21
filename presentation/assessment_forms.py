"""Outcome, assessment and linked-question form validation (FR7, FR10–13)."""

from decimal import Decimal
from django import forms
from .form_base import ArabicForm
from .i18n import label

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
