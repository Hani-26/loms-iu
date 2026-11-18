"""One-time reset explicitly requested for the synthetic demo accounts."""
from django.contrib.auth.hashers import make_password
from django.db import migrations


def reset_demo_passwords(apps, schema_editor):
    User = apps.get_model("auth", "User")
    for user in User.objects.using(schema_editor.connection.alias).all():
        user.password = make_password(user.username + "@")
        user.save(using=schema_editor.connection.alias, update_fields=["password"])


class Migration(migrations.Migration):
    dependencies = [("repository", "0009_preserve_audits_on_course_deletion")]
    operations = [migrations.RunPython(reset_demo_passwords)]
