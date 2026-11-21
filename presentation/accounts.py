"""Administrator account forms backed by application services."""

from django import forms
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


class AccountForm(forms.Form):
    """Validate new staff identities and the selected application roles."""

    username = forms.CharField(max_length=150)
    full_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)
    password = forms.CharField(widget=forms.PasswordInput)
    roles = forms.MultipleChoiceField(choices=ROLE_CHOICES, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.label = account_text(field.label or name.replace("_", " ").capitalize())
            if field.help_text:
                field.help_text = account_text(field.help_text)
            if name != "roles":
                field.widget.attrs["class"] = "form-control"
        self.fields["password"].widget.attrs["autocomplete"] = "new-password"
        self.fields["roles"].choices = [
            (value, account_text(value.replace("_", " ").title())) for value, _ in ROLE_CHOICES
        ]


class AccountEditForm(AccountForm):
    """Edit account status and roles with an optional password replacement."""

    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    is_active = forms.BooleanField(required=False, label="Account active")
    full_name = None
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput,
        label="New password",
        help_text="Leave blank to keep the current password.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].widget.attrs["class"] = "form-check-input"

    def clean_roles(self):
        """Reject unsupported combinations while preserving the dual teaching role."""
        roles = set(self.cleaned_data["roles"])
        if len(roles) > 1 and roles != {"instructor", "coordinator"}:
            raise forms.ValidationError(
                account_text("Only Instructor and Coordinator can be combined.")
            )
        return roles


@login_required
@require_http_methods(["GET", "POST"])
def manage_accounts(request):
    """Create and browse staff accounts through the service boundary."""
    service = AccountService()
    if not service.can_manage(request.user.pk):
        return HttpResponseForbidden("Administrator access required.")
    form = AccountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            service.create(request.user.pk, form.cleaned_data)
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
    try:
        target = service.get(request.user.pk, user_id)
    except ObjectDoesNotExist as exc:
        raise Http404 from exc
    initial = {
        name: getattr(target, name)
        for name in ("username", "first_name", "last_name", "email", "is_active")
    }
    initial["roles"] = list(target.loms_role.values_list("role", flat=True))
    form = AccountEditForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and request.POST.get("action") == "delete":
        try:
            service.delete(request.user.pk, user_id, request.POST.get("confirm_username", ""))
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
    elif request.method == "POST" and form.is_valid():
        try:
            target = service.update(request.user.pk, user_id, form.cleaned_data)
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
