"""Administrator-only account provisioning."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from repository.models import ROLE_CHOICES, UserRole
from repository.provisioning import ProvisionRepository


class AccountForm(forms.Form):
    username = forms.CharField(max_length=150)
    full_name = forms.CharField(max_length=150, required=False)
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
        except (ValueError, ValidationError) as exc:
            form.add_error(None, exc.messages if isinstance(exc, ValidationError) else str(exc))
        except IntegrityError:
            form.add_error("username", "This username is already in use.")
        else:
            messages.success(request, "Account created and roles assigned.")
            return redirect("manage_accounts")
    response = render(request, "manage_accounts.html", {"form": form})
    response["Cache-Control"] = "no-store, private"
    return response
