"""Administrator staffing editor."""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.forms import formset_factory
from django.shortcuts import render, redirect
from services.assignments import AssignmentService
from .i18n import ui_text
from .http_errors import handled


class StaffAssignmentForm(forms.Form):
    """Validate a coordinator and instructor choice for every current section."""

    section_id = forms.IntegerField(widget=forms.HiddenInput)
    instructor = forms.TypedChoiceField(
        coerce=int, widget=forms.Select(attrs={"class": "form-select"})
    )

    def __init__(self, *args, choices, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["instructor"].choices = choices
        self.fields["instructor"].label = ui_text("مدرس الشعبة")


@login_required
@handled
def assignments(request, offering_id):
    """Review every existing section before atomically saving staffing."""
    service = AssignmentService()
    data = service.details(request.user.pk, offering_id)
    snapshot = data["snapshot"]

    def choices(rows):
        """Format eligible staff identities for the assignment dropdown."""
        return [
            (
                row["id"],
                (" ".join((row["first_name"], row["last_name"])).strip() or row["username"])
                + " ("
                + row["username"]
                + ")",
            )
            for row in rows
        ]

    form = forms.Form(request.POST or None)
    form.fields["coordinator"] = forms.TypedChoiceField(
        coerce=int,
        label=ui_text("منسق المقرر"),
        choices=choices(data["coordinators"]),
        initial=snapshot.coordinator_id,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    formset = formset_factory(StaffAssignmentForm, extra=0)(
        request.POST or None,
        initial=[
            {"section_id": group.id, "instructor": group.instructor_id} for group in snapshot.groups
        ],
        form_kwargs={"choices": choices(data["instructors"])},
    )
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        response = save_assignments(request, form, formset, offering_id)
        if response is not None:
            return response
    return render(
        request,
        "assignments.html",
        {
            "snapshot": snapshot,
            "form": form,
            "formset": formset,
            "rows": list(zip(snapshot.groups, formset)),
        },
    )


def save_assignments(request, form: forms.Form, formset, offering_id: int):
    """Reject duplicated section identities before adapting the validated staffing command."""
    rows = [row.cleaned_data for row in formset]
    if len({row["section_id"] for row in rows}) != len(rows):
        form.add_error(None, ui_text("تكررت الشعبة في الطلب. أعد تحميل الصفحة."))
    else:
        AssignmentService().save(
            request.user.pk,
            offering_id,
            form.cleaned_data["coordinator"],
            {row["section_id"]: row["instructor"] for row in rows},
        )
        messages.success(request, ui_text("تم حفظ تعيينات المقرر."))
        return redirect("course", offering_id=offering_id)
