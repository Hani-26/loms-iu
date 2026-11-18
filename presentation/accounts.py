"""Administrator-only account provisioning."""
from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from repository.models import ROLE_CHOICES, UserRole
from repository.provisioning import ProvisionRepository


class AccountForm(forms.Form):
    username = forms.CharField(max_length=150)
    full_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)
    password = forms.CharField(widget=forms.PasswordInput)
    roles = forms.MultipleChoiceField(choices=ROLE_CHOICES, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != "roles":
                field.widget.attrs["class"] = "form-control"
        self.fields["password"].widget.attrs["autocomplete"] = "new-password"
        self.fields["roles"].choices = [(value, value.replace("_", " ").title()) for value, _ in ROLE_CHOICES]



@login_required
@require_http_methods(["GET", "POST"])
def manage_accounts(request):
    if not UserRole.objects.filter(user=request.user, role="administrator").exists():
        return HttpResponseForbidden("Administrator access required.")
    form = AccountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            ProvisionRepository().user(
                form.cleaned_data["username"], tuple(form.cleaned_data["roles"]),
                form.cleaned_data["password"], full_name=form.cleaned_data["full_name"])
            get_user_model().objects.filter(username=form.cleaned_data["username"]).update(email=form.cleaned_data["email"])
        except (ValueError, ValidationError) as exc:
            form.add_error(None, exc.messages if isinstance(exc, ValidationError) else str(exc))
        except IntegrityError:
            form.add_error("username", "This username is already in use.")
        else:
            messages.success(request, "Account created and roles assigned.")
            return redirect("manage_accounts")
    response = render(request, "manage_accounts.html", {"form": form, "accounts": get_user_model().objects.order_by("username").prefetch_related("loms_role")})
    response["Cache-Control"] = "no-store, private"
    return response


class AccountEditForm(AccountForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    is_active = forms.BooleanField(required=False, label="Account active")
    full_name = None
    password = forms.CharField(required=False, widget=forms.PasswordInput,
                               label="New password", help_text="Leave blank to keep the current password.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].widget.attrs["class"] = "form-check-input"

    def clean_roles(self):
        roles = set(self.cleaned_data["roles"])
        if len(roles) > 1 and roles != {"instructor", "coordinator"}:
            raise forms.ValidationError("Only Instructor and Coordinator can be combined.")
        return roles


def protect_administrator(actor, target, roles, active):
    removing = not active or "administrator" not in roles
    if removing and UserRole.objects.filter(user=target, role="administrator").exists():
        if target.pk == actor.pk:
            raise ValueError("You cannot remove your own administrator access or delete your own account.")
        if not UserRole.objects.filter(role="administrator", user__is_active=True).exclude(user=target).exists():
            raise ValueError("Keep at least one active administrator.")


@login_required
@require_http_methods(["GET", "POST"])
def edit_account(request, user_id):
    if not UserRole.objects.filter(user=request.user, role="administrator").exists():
        return HttpResponseForbidden("Administrator access required.")
    target = get_object_or_404(get_user_model(), pk=user_id)
    initial = {name: getattr(target, name) for name in ("username", "first_name", "last_name", "email", "is_active")}
    initial["roles"] = list(target.loms_role.values_list("role", flat=True))
    form = AccountEditForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and request.POST.get("action") == "delete":
        try:
            with transaction.atomic():
                list(UserRole.objects.select_for_update().filter(role="administrator"))
                target = get_user_model().objects.select_for_update().get(pk=user_id)
                protect_administrator(request.user, target, set(), False)
                if request.POST.get("confirm_username") != target.username:
                    raise ValueError("Type the exact username to confirm deletion.")
                target.delete()
        except (ValueError, ProtectedError) as exc:
            error = str(exc) if isinstance(exc, ValueError) else "This account is linked to courses or audit history. Reassign its courses and deactivate the account to preserve its history."
            form = AccountEditForm(data={**initial, "password": ""})
            form.is_valid()
            form.add_error(None, error)
        else:
            messages.success(request, "Account deleted.")
            return redirect("manage_accounts")
    elif request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                list(UserRole.objects.select_for_update().filter(role="administrator"))
                target = get_user_model().objects.select_for_update().get(pk=user_id)
                protect_administrator(request.user, target, form.cleaned_data["roles"], form.cleaned_data["is_active"])
                for name in ("username", "first_name", "last_name", "email", "is_active"):
                    setattr(target, name, form.cleaned_data[name])
                if form.cleaned_data["password"]:
                    validate_password(form.cleaned_data["password"], target)
                    target.set_password(form.cleaned_data["password"])
                target.full_clean()
                target.save()
                target.loms_role.exclude(role__in=form.cleaned_data["roles"]).delete()
                for role in form.cleaned_data["roles"]:
                    UserRole.objects.get_or_create(user=target, role=role)
        except (ValueError, ValidationError, IntegrityError) as exc:
            form.add_error(None, "; ".join(exc.messages) if isinstance(exc, ValidationError) else "This username is already in use." if isinstance(exc, IntegrityError) else str(exc))
        else:
            if request.user.pk == target.pk:
                update_session_auth_hash(request, target)
            messages.success(request, "Account updated.")
            return redirect("edit_account", user_id=target.pk)
    response = render(request, "edit_account.html", {"form": form, "account": target})
    response["Cache-Control"] = "no-store, private"
    return response
