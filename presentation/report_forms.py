"""Narrative, improvement and report reopening inputs (FR19, FR23)."""

from django import forms
from domain.objects import FACULTY_FIELDS
from .form_base import ArabicForm
from .i18n import label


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


class ReopenForm(ArabicForm):
    """FR23 records the authorization and reason rather than an unaudited toggle."""

    reason = forms.CharField(
        label="سبب إعادة الفتح ومرجع التفويض", widget=forms.Textarea(attrs={"rows": 3})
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
