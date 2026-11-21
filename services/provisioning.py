"""Trusted command-line setup; no self-registration or extra user-facing features."""

from hijridate import Hijri
from repository.provisioning import ProvisionRepository
from .base import BaseService


class ProvisionService(BaseService):
    """Operator deployment tooling, a design decision supporting FR2/5/8."""

    def create_user(
        self, username: str, role: str | tuple[str, ...], password: str, *, full_name: str = ""
    ) -> int:
        """Bootstrap user; invoking process must already possess server access."""
        return ProvisionRepository().user(username, role, password, full_name=full_name)

    def create_offering(self, values: dict, assignments: dict[str, str]) -> int:
        """Use explicit department-supplied section assignments and Hijri period."""
        if values.get("hijri_date"):
            Hijri(*map(int, values["hijri_date"].split("-")))
        return ProvisionRepository().offering(dict(values), assignments)

    def seed(self, sections: int, students: int, password: str) -> int:
        """Seed a fresh development database and compute initial outcomes/notices."""
        key = ProvisionRepository().seed(sections, students, password)
        with self.repository.locked(key):
            self.refresh(key)
        return key
