"""Department review queue and approved outcome map adapters."""

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from services.pilot import PilotService
from .http_errors import handled


@login_required
@handled
def review_queue(request: HttpRequest) -> HttpResponse:
    """Show authorized department-head report work."""
    rows = PilotService().review_queue(request.user.pk)
    state = request.GET.get("state", "")
    if state in {"draft", "section_submitted", "course_submitted", "approved"}:
        rows = [row for row in rows if row["report__state"] == state]
    return render(request, "review_queue.html", {"offerings": rows, "state_filter": state})


@login_required
@handled
def program_map(request: HttpRequest) -> HttpResponse:
    """Show approved outcome coverage."""
    return render(
        request, "program_map.html", {"groups": PilotService().program_map(request.user.pk)}
    )
