"""Account menu capabilities supplied by application services."""

from services.accounts import AccountService


def account_navigation(request):
    """Show account management to active application administrators."""
    return {
        "can_manage_accounts": request.user.is_authenticated
        and AccountService().can_manage(request.user.pk)
    }
