"""Student identity conflicts, enrollment import and status."""

from .contracts import RosterPort

from . import models as m


class RosterRepository(RosterPort):
    """Student identity conflicts, enrollment import and status."""

    def roster_section_conflicts(self, section_id: int, numbers: list[str]) -> list[str]:
        """Check duplicate course enrollment without exposing another section's roster."""
        offering_id = m.Section.objects.values_list("offering_id", flat=True).get(pk=section_id)
        return list(
            m.Enrollment.objects.filter(
                section__offering_id=offering_id, student__number__in=numbers
            )
            .exclude(section_id=section_id)
            .values_list("student__number", flat=True)
        )

    def roster_name_conflicts(self, rows: list[dict]) -> list[str]:
        """Return conflicting identifiers only; do not disclose other student names."""
        existing = dict(
            m.Student.objects.filter(number__in=[r["number"] for r in rows]).values_list(
                "number", "name"
            )
        )
        return [
            r["number"]
            for r in rows
            if r["number"] in existing and existing[r["number"]] != r["name"]
        ]

    def import_roster(self, section_id: int, rows: list[dict]) -> int:
        """Upsert supplied students atomically; omitted rows are deliberately retained."""
        section = m.Section.objects.get(pk=section_id)
        for row in rows:
            student, created = m.Student.objects.get_or_create(
                number=row["number"], defaults={"name": row["name"]}
            )
            if not created and student.name != row["name"]:
                raise ValueError(f"رقم الطالب {student.number} مسجل باسم مختلف")
            if (
                m.Enrollment.objects.filter(
                    student=student, section__offering_id=section.offering_id
                )
                .exclude(section_id=section_id)
                .exists()
            ):
                raise ValueError(f"الطالب {student.number} مسجل في شعبة أخرى للمقرر")
            enrollment, _ = m.Enrollment.objects.get_or_create(
                section_id=section_id, student=student, defaults={"status": row["status"]}
            )
            enrollment.status = row["status"]
            enrollment.full_clean()
            enrollment.save(update_fields=["status"])
        return len(rows)

    def set_enrollment_status(self, enrollment_id: int, status: str) -> None:
        """Update only the status after service scope and state validation."""
        row = m.Enrollment.objects.get(pk=enrollment_id)
        row.status = status
        row.full_clean()
        row.save(update_fields=["status"])
