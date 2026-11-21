"""Staff account creation/edit validation and translated widgets."""

from django import forms
from services.accounts import ROLE_CHOICES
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
