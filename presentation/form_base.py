"""Shared Arabic/English labels and Bootstrap form widgets."""

from django import forms
from .i18n import label


class ArabicForm(forms.Form):
    """Consistent accessible Bootstrap styling for all inputs."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            prepare_field(field)


def prepare_field(field: forms.Field) -> None:
    """Translate one field's display labels and apply the existing accessible widget classes."""
    if field.label:
        field.label = label(field.label)
    if isinstance(field, forms.ChoiceField):
        field.choices = [(value, label(text)) for value, text in field.choices]
    field.widget.attrs["class"] = (
        "form-select" if isinstance(field.widget, forms.Select) else "form-control"
    )
