"""Small form factories for explicit Blackboard column and source-maximum selection."""

from decimal import Decimal
from django import forms
from domain.assessment_columns import source_maximum
from domain.source_rosters import ID_HEADERS
from .assessment_forms import ASSESSMENTS
from .i18n import ui_text


def student_field(headers: list[str]) -> forms.Field:
    """Suggest the actual Student ID column, leaving the final selection visible."""
    columns = [(str(i), f"{i + 1} · {label}") for i, label in enumerate(headers)]
    return forms.TypedChoiceField(
        label=ui_text("عمود رقم الطالب"),
        choices=columns,
        coerce=int,
        initial=next((i for i, h in enumerate(headers) if h in ID_HEADERS), 0),
    )


def question_targets(group) -> list[tuple[str, str]]:
    """Direct numeric imports are offered only for manual questions."""
    return [
        (str(q.id), f"{q.assessment_id} · {q.number} / {q.max_mark}")
        for q in group.items
        if not q.answer_key
    ]


def assessment_targets(group) -> list[tuple[str, str]]:
    """Label aggregate mappings explicitly as estimates, with assessment identity and kind."""
    return [
        (
            f"assessment:{a['id']}",
            f"{ui_text('توزيع إجمالي التقييم تقديرياً')} · {a['id']} · {ui_text(dict(ASSESSMENTS)[a['kind']])}",
        )
        for a in group.assessments
    ]


def maximum_field(header: str) -> forms.Field:
    """Prefill source points from the header while allowing the instructor to correct them."""
    return forms.DecimalField(
        label=f"{ui_text('الدرجة القصوى عند توزيع إجمالي التقييم')} · {header}",
        required=False,
        min_value=Decimal("0.01"),
        max_digits=8,
        decimal_places=2,
        initial=source_maximum(header),
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


def style_choices(form: forms.Form) -> None:
    """Apply select styling without treating decimal inputs or checkboxes as selects."""
    for field in form.fields.values():
        if isinstance(field, forms.ChoiceField):
            field.widget.attrs["class"] = "form-select"


def column_form(rows: list[list[str]], group, post) -> forms.Form:
    """Build independent destination and optional source-maximum inputs for each column."""
    form = forms.Form(post)
    form.fields["student_column"] = student_field(rows[0])
    targets = [("", ui_text("تجاهل العمود")), ("grade", ui_text("التقدير النهائي"))]
    targets += question_targets(group) + assessment_targets(group)
    for i, header in enumerate(rows[0]):
        form.fields[f"column_{i}"] = forms.ChoiceField(
            label=header, choices=targets, required=False
        )
        form.fields[f"maximum_{i}"] = maximum_field(header)
    form.fields["allow_estimates"] = forms.BooleanField(
        label=ui_text("أوافق على توزيع إجمالي التقييم تقديرياً على أسئلته"), required=False
    )
    style_choices(form)
    return form


def mapping_values(values: dict, width: int) -> dict[int, str]:
    """Collect validated destination selections, including ignored columns."""
    return {index: values[f"column_{index}"] for index in range(width)}


def maximum_values(values: dict, width: int) -> dict[int, str]:
    """Serialize only supplied source maxima for the service command."""
    return {
        i: str(values[f"maximum_{i}"])
        for i in range(width)
        if values.get(f"maximum_{i}") is not None
    }


def require_estimate_agreement(mapping: dict, agreed: bool) -> None:
    """Aggregate mappings always require an explicit instructor choice."""
    estimated = any(t.startswith("assessment:") for t in mapping.values())
    if estimated and not agreed:
        raise ValueError(ui_text("أكد موافقتك على التوزيع التقديري قبل المعاينة."))
