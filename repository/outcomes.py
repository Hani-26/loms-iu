"""Outcome categories, persisted results and current notifications."""

from .contracts import OutcomePort

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from . import models as m


class OutcomeRepository(OutcomePort):
    """Outcome categories, persisted results and current notifications."""

    def domains(self) -> list[dict]:
        """Return original domains plus user-added bilingual domains."""
        english = ["Knowledge and understanding", "Skills", "Values, autonomy and responsibility"]
        return [
            {"code": code, "name_ar": name, "name_en": en}
            for (code, name), en in zip(m.DOMAIN_CHOICES, english)
        ] + list(m.OutcomeCategory.objects.values("code", "name_ar", "name_en"))

    def add_domain(self, names: dict[str, str]) -> str:
        """Persist a validated bilingual domain without renaming original choices."""
        from uuid import uuid4

        try:
            with transaction.atomic():
                domain = m.OutcomeCategory(code="d" + uuid4().hex[:11], **names)
                domain.full_clean()
                domain.save()
                return domain.code
        except (ValidationError, IntegrityError) as exc:
            raise ValueError("A domain with this Arabic or English name already exists.") from exc

    def save_results(self, offering_id: int, results: list[dict], notices: list[dict]) -> None:
        """Persist calculated postconditions and replace deduplicated current notices."""
        m.Outcome.objects.bulk_update(
            [m.Outcome(id=r["id"], actual=r["actual"], achieved=r["achieved"]) for r in results],
            ["actual", "achieved"],
        )
        m.Notification.objects.filter(section__offering_id=offering_id).delete()
        m.Notification.objects.bulk_create(
            [m.Notification(**n) for n in notices], ignore_conflicts=True
        )

    def notifications(self, user_id: int, offering_id: int) -> list[dict]:
        """Return only the recipient's current notices."""
        return list(
            m.Notification.objects.filter(
                recipient_id=user_id, section__offering_id=offering_id
            ).values("outcome__code", "section__number", "actual", "target")
        )

    def approved_outcome_map(self):
        """Read approved course-outcome coverage without loading student records."""
        return list(
            m.Outcome.objects.filter(
                offering__report__state="approved", offering__trashed_at__isnull=True
            )
            .exclude(program_code="")
            .order_by(
                "program_code",
                "offering__course_code",
                "-offering__hijri_year",
                "-offering__semester",
                "code",
            )
            .values(
                "program_code",
                "code",
                "target",
                "actual",
                "offering_id",
                "offering__course_code",
                "offering__hijri_year",
                "offering__semester",
            )
        )
