"""Administrator account forms backed by application services."""

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from services.accounts import AccountService, ROLE_CHOICES
from .account_i18n import account_text


from .account_forms import AccountForm, AccountEditForm


@login_required
@require_http_methods(["GET", "POST"])
def manage_accounts(request):
    """Create and browse staff accounts through the service boundary."""
    service = AccountService()
    if not service.can_manage(request.user.pk):
        return HttpResponseForbidden("Administrator access required.")
    form = AccountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        response = create_account(request, form)
        if response is not None:
            return response
    filters = {key: request.GET.get(key, "").strip() for key in ("q", "role", "status")}
    page = Paginator(
        service.accounts(request.user.pk, filters["q"], filters["role"], filters["status"]), 25
    ).get_page(request.GET.get("page"))
    response = render(
        request,
        "manage_accounts.html",
        {
            "form": form,
            "accounts": page,
            "page_obj": page,
            "filters": filters,
            "role_choices": ROLE_CHOICES,
        },
    )
    response["Cache-Control"] = "no-store, private"
    return response


@login_required
@require_http_methods(["GET", "POST"])
def edit_account(request, user_id):
    """Edit or explicitly delete an account through the service boundary."""
    service = AccountService()
    if not service.can_manage(request.user.pk):
        return HttpResponseForbidden("Administrator access required.")
    target = editable_account(service, request.user.pk, user_id)
    initial = account_initial(target)
    form = AccountEditForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST":
        response = account_command(request, user_id, form)
        if response is not None:
            return response
    response = render(
        request,
        "edit_account.html",
        {
            "form": form,
            "account": target,
            "assignments": service.assignments(request.user.pk, user_id),
        },
    )
    response["Cache-Control"] = "no-store, private"
    return response


def delete_account(request, user_id: int, form: AccountEditForm):
    """Apply confirmed deletion or attach its existing recoverable form error."""
    try:
        AccountService().delete(request.user.pk, user_id, request.POST.get("confirm_username", ""))
    except (ValueError, ProtectedError) as exc:
        error = (
            str(exc)
            if isinstance(exc, ValueError)
            else (
                "This account is linked to courses or audit history. Reassign its "
                "courses and deactivate the account to preserve its history."
            )
        )
        form.add_error(None, account_text(error))
    else:
        messages.success(request, account_text("Account deleted."))
        return redirect("manage_accounts")


def update_account(request, user_id: int, form: AccountEditForm):
    """Save staff edits and preserve the editor's session after a self-password change."""
    try:
        target = AccountService().update(request.user.pk, user_id, form.cleaned_data)
    except (ValueError, ValidationError, IntegrityError) as exc:
        form.add_error(
            None,
            (
                [account_text(message) for message in exc.messages]
                if isinstance(exc, ValidationError)
                else account_text(
                    "This username is already in use."
                    if isinstance(exc, IntegrityError)
                    else str(exc)
                )
            ),
        )
    else:
        if request.user.pk == target.pk:
            update_session_auth_hash(request, target)
        messages.success(request, account_text("Account updated."))
        return redirect("edit_account", user_id=target.pk)


def create_account(request, form: AccountForm):
    """Create an account or attach its existing field/domain errors to the submitted form."""
    try:
        AccountService().create(request.user.pk, form.cleaned_data)
    except (ValueError, ValidationError) as exc:
        form.add_error(
            None,
            (
                [account_text(message) for message in exc.messages]
                if isinstance(exc, ValidationError)
                else account_text(str(exc))
            ),
        )
    except IntegrityError:
        form.add_error("username", account_text("This username is already in use."))
    else:
        messages.success(request, account_text("Account created and roles assigned."))
        return redirect("manage_accounts")


def account_initial(target) -> dict:
    """Populate only the existing editable identity, status and role fields."""
    initial = {
        name: getattr(target, name)
        for name in ("username", "first_name", "last_name", "email", "is_active")
    }
    initial["roles"] = list(target.loms_role.values_list("role", flat=True))
    return initial


def editable_account(service: AccountService, actor_id: int, user_id: int):
    """Translate an authorized missing staff identity into the existing HTTP 404 response."""
    try:
        target = service.get(actor_id, user_id)
    except ObjectDoesNotExist as exc:
        raise Http404 from exc

    return target


def account_command(request, user_id: int, form: AccountEditForm):
    """Dispatch deletion before form validation, otherwise save only a valid staff edit."""
    if request.POST.get("action") == "delete":
        return delete_account(request, user_id, form)
    if form.is_valid():
        return update_account(request, user_id, form)
    return None
