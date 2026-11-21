"""Authenticated interactive diagram viewer and private file responses."""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from services.diagram_workspace import DiagramWorkspaceService, DIAGRAMS
from .http_errors import handled


@login_required
@handled
def workspace(request):
    """Render an organized selector with zoom, pan, and source downloads."""
    DiagramWorkspaceService().authorize(request.user.pk)
    return render(request, "diagrams.html", {"diagrams": DIAGRAMS})


@login_required
@handled
def asset(request, key, extension):
    """Recheck authorization for every image and source download."""
    content = DiagramWorkspaceService().asset(request.user.pk, key, extension)
    types = {"svg": "image/svg+xml", "png": "image/png", "puml": "text/plain; charset=utf-8"}
    response = HttpResponse(content, content_type=types[extension])
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
