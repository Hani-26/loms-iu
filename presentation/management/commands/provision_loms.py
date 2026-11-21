"""Trusted operator creates accounts and offerings from department assignments."""

import json
import os
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    """No public registration or model-admin bypass of locks is exposed."""

    help = "Provision user (--username, --role) or offering from --offering-json."

    def add_arguments(self, parser: object) -> None:
        """Accept explicit role/user or a complete offering configuration."""
        parser.add_argument("--username")
        parser.add_argument(
            "--role",
            action="append",
            choices=[
                "administrator",
                "coordinator",
                "instructor",
                "department_head",
                "quality_reviewer",
            ],
        )
        parser.add_argument("--full-name", default="")
        parser.add_argument("--offering-json")

    def handle(self, *args: object, **options: object) -> None:
        """Route setup to services; password travels via environment, not argv."""
        from services.provisioning import ProvisionService

        service = ProvisionService()
        if options["username"] and options["role"] and not options["offering_json"]:
            password = os.getenv("LOMS_USER_PASSWORD")
            if not password:
                raise CommandError("Set LOMS_USER_PASSWORD")
            key = service.create_user(
                options["username"],
                tuple(options["role"]),
                password,
                full_name=options["full_name"],
            )
        elif options["offering_json"] and not options["username"]:
            with open(options["offering_json"], encoding="utf-8") as stream:
                values = json.load(stream)
            assignments = values.pop("sections")
            key = service.create_offering(values, assignments)
        else:
            raise CommandError("Specify --username and --role, or --offering-json")
        self.stdout.write(self.style.SUCCESS(f"Created {key}"))
