"""Management commands remain available through the presentation adapter."""
from io import StringIO
import pytest
from django.core.management import call_command, get_commands
from django.core.management.base import CommandError


def test_operator_commands_resolve_from_presentation(monkeypatch):
    assert get_commands()['seed_loms'] == 'presentation'
    assert get_commands()['provision_loms'] == 'presentation'
    monkeypatch.delenv('LOMS_SEED_PASSWORD', raising=False)
    with pytest.raises(CommandError, match='LOMS_SEED_PASSWORD'):
        call_command('seed_loms', stdout=StringIO())


def test_operator_provisioning_still_creates_account(db, monkeypatch):
    from django.contrib.auth import get_user_model
    monkeypatch.setenv('LOMS_USER_PASSWORD', 'Example!Strong1448')
    call_command('provision_loms', username='operator-test', role=['instructor'],
                 full_name='مدرس تجريبي', stdout=StringIO())
    user = get_user_model().objects.get(username='operator-test')
    assert user.check_password('Example!Strong1448')
    assert list(user.loms_role.values_list('role', flat=True)) == ['instructor']

