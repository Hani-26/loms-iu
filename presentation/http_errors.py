"""Shared HTTP error translation and private-response cache policy."""

from decimal import InvalidOperation
from functools import wraps
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from domain.revisions import StaleEdit
from services.exporting import ExportBusy, ReportConversionError
from .i18n import error_text
from .conflicts import editor_conflict


def handled(view: object) -> object:
    """Render actionable Arabic errors without leaking tracebacks or private data."""

    @wraps(view)
    def wrapped(request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        """Translate service failures and prohibit caching of private responses."""
        try:
            response = view(request, *args, **kwargs)
        except PermissionError as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=403)
        except StaleEdit:
            response = editor_conflict(request, kwargs.get("offering_id"), kwargs.get("outcome_id"))
        except ExportBusy as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=429)
            response["Retry-After"] = "3"
        except ReportConversionError as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=503)
        except (ValueError, InvalidOperation, KeyError) as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=400)
        response["Cache-Control"] = "no-store, private"
        return response

    return wrapped
