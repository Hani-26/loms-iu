from repository.models import UserRole

def account_navigation(request):
    return {"can_manage_accounts": request.user.is_authenticated and UserRole.objects.filter(user=request.user, role="administrator").exists()}
