"""New subject and approved setup reuse adapters."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from services.setup_reuse import SetupReuseService
from .forms import SubjectForm, SectionFormSet
from .i18n import ui_text
from services.subjects import SubjectService
from .http_errors import handled


@login_required
@handled
def subject_new(request: HttpRequest) -> HttpResponse:
    """Create a subject and assigned sections in one validated transaction."""
    service = SubjectService()
    choices = service.choices(request.user.pk)
    form = SubjectForm(request.POST or None, coordinators=choices["coordinators"])
    sections = SectionFormSet(
        request.POST or None, prefix="sections", form_kwargs={"instructors": choices["instructors"]}
    )
    if request.method == "POST" and form.is_valid() and sections.is_valid():
        key = service.create(
            request.user.pk,
            form.cleaned_data,
            retained_sections(sections),
        )
        return redirect("course", offering_id=key)
    return render(request, "subject_new.html", {"form": form, "sections": sections})


@login_required
@handled
def setup_reuse(request: HttpRequest, offering_id: int) -> HttpResponse:
    """Preview and confirm reuse of an approved course setup."""
    service = SetupReuseService()
    if request.method == "POST":
        service.copy(request.user.pk, offering_id, int(request.POST.get("source", "0")))
        messages.success(request, ui_text("تم الحفظ بنجاح"))
        return redirect("course", offering_id=offering_id)
    preview = service.preview(request.user.pk, offering_id)
    return render(request, "setup_reuse.html", {"offering_id": offering_id, "preview": preview})


def retained_sections(sections) -> list[dict]:
    """Exclude blank extra forms and explicitly removed rows from the subject command."""
    return [f.cleaned_data for f in sections if f.cleaned_data and not f.cleaned_data.get("DELETE")]
