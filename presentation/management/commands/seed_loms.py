"""Create the reproducible NFR1-2 data set in a fresh database."""

import os
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    """Seed explicitly chosen size; use LOMS_SEED_PASSWORD, never a fixed credential."""

    help = "Seed LOMS demo; default 30 sections and 2,000 students (fresh DB only)."

    def add_arguments(self, parser: object) -> None:
        """Expose the two SRS scale dimensions."""
        parser.add_argument("--sections", type=int, default=30)
        parser.add_argument("--students", type=int, default=2000)

    def handle(self, *args: object, **options: object) -> None:
        """Load service lazily at the Django composition root."""
        from services.provisioning import ProvisionService

        password = os.getenv("LOMS_SEED_PASSWORD")
        if not password:
            raise CommandError("Set LOMS_SEED_PASSWORD to a strong development password.")
        key = ProvisionService().seed(options["sections"], options["students"], password)
        self.stdout.write(
            self.style.SUCCESS(
                f"Offering {key}: {options['sections']} sections, {options['students']} students. Users: administrator, coordinator, instructor, department_head, quality_reviewer."
            )
        )
