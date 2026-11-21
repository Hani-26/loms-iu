"""Repository composition and the shared transaction boundary for course writes."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db import IntegrityError, transaction

from . import models as m
from .contracts import Repository
from .identity import IdentityRepository
from .catalog import CatalogRepository
from .snapshots import SnapshotRepository
from .outcomes import OutcomeRepository
from .improvements import ImprovementRepository
from .teaching import TeachingRepository
from .reports import ReportRepository
from .roster import RosterRepository
from .audit import AuditRepository


@dataclass
class DjangoRepository(Repository):
    """Compose focused repositories using Django's shared transactional connection."""

    identity: IdentityRepository = field(default_factory=IdentityRepository)
    catalog: CatalogRepository = field(default_factory=CatalogRepository)
    snapshots: SnapshotRepository = field(default_factory=SnapshotRepository)
    outcomes: OutcomeRepository = field(default_factory=OutcomeRepository)
    improvements: ImprovementRepository = field(default_factory=ImprovementRepository)
    teaching: TeachingRepository = field(default_factory=TeachingRepository)
    reports: ReportRepository = field(default_factory=ReportRepository)
    roster: RosterRepository = field(default_factory=RosterRepository)
    audit: AuditRepository = field(default_factory=AuditRepository)

    @contextmanager
    def locked(self, offering_id: int) -> Iterator[None]:
        """Serialize all offering writes against approval/import on PostgreSQL."""
        try:
            with transaction.atomic():
                m.CourseOffering.objects.select_for_update().get(pk=offering_id)
                yield
        except (IntegrityError, ValidationError) as exc:
            raise ValueError("بيانات غير صالحة أو مكررة؛ لم يتم حفظ أي تغيير") from exc
        except ObjectDoesNotExist as exc:
            raise ValueError("المقرر أو السجل المطلوب غير موجود") from exc
