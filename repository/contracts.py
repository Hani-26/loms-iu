"""Storage ports consumed by application services, independent of Django ORM.

These Protocol declarations are interfaces, not fallback implementations. Every
production port has an explicit ORM implementation; contract tests reject missing
methods and exercise injected non-ORM identity/snapshot implementations.
"""

from abc import abstractmethod
from contextlib import AbstractContextManager
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class IdentityPort(Protocol):
    """Storage contract for identity operations."""

    @abstractmethod
    def identity(self, user_id: int) -> dict:
        """Resolve active identity from storage; never trust caller-supplied roles."""
        ...

    @abstractmethod
    def report_names(self, user_ids: set[int]) -> dict[int, str]:
        """Return printable names for the assigned staff on a course report."""
        ...


@runtime_checkable
class CatalogPort(Protocol):
    """Storage contract for catalog operations."""

    @abstractmethod
    def offerings(self, actor: dict, filters: dict | None = None) -> list[dict]:
        """Return only authorized offering headers, using one aggregate query."""
        ...

    @abstractmethod
    def instructor_dashboard(self, user_id: int) -> list[dict]:
        """Fetch assigned, non-trashed section summaries in four bounded queries."""
        ...

    @abstractmethod
    def previous_setup_id(self, snapshot, actor) -> Any:
        """Find the latest earlier approved setup the caller may access."""
        ...

    @abstractmethod
    def previous(self, identity: dict) -> dict[str, Any]:
        """FR24 nearest earlier approved offering, matched by course and outcome code."""
        ...


@runtime_checkable
class SnapshotPort(Protocol):
    """Storage contract for snapshots operations."""

    @abstractmethod
    def snapshot(self, offering_id: int) -> dict:
        """Read one committed graph, or join the caller's protected write transaction."""
        ...


@runtime_checkable
class OutcomePort(Protocol):
    """Storage contract for outcomes operations."""

    @abstractmethod
    def domains(self) -> list[dict]:
        """Return original domains plus user-added bilingual domains."""
        ...

    @abstractmethod
    def add_domain(self, names: dict[str, str]) -> str:
        """Persist a validated bilingual domain without renaming original choices."""
        ...

    @abstractmethod
    def save_results(self, offering_id: int, results: list[dict], notices: list[dict]) -> None:
        """Persist calculated postconditions and replace deduplicated current notices."""
        ...

    @abstractmethod
    def notifications(self, user_id: int, offering_id: int) -> list[dict]:
        """Return only the recipient's current notices."""
        ...

    @abstractmethod
    def approved_outcome_map(self) -> Any:
        """Read approved course-outcome coverage without loading student records."""
        ...


@runtime_checkable
class ImprovementPort(Protocol):
    """Storage contract for improvements operations."""

    @abstractmethod
    def improvement_actions(self, offering_id) -> Any:
        """Read actions keyed by the course outcome ID."""
        ...

    @abstractmethod
    def previous_improvement_actions(self, prior_id) -> Any:
        """Match prior approved actions by outcome code rather than database ID."""
        ...

    @abstractmethod
    def save_improvement_action(self, outcome_id, values) -> Any:
        """Save one validated action."""
        ...


@runtime_checkable
class TeachingPort(Protocol):
    """Storage contract for teaching operations."""

    @abstractmethod
    def put(self, entity: str, values: dict, identity: dict) -> tuple[int, dict | None]:
        """Create/update one allowlisted entity with model validation."""
        ...

    @abstractmethod
    def set_links(self, question_id: int, outcome_ids: tuple[int, ...]) -> list[int]:
        """Replace one validated nonempty link set, returning prior IDs."""
        ...

    @abstractmethod
    def set_grade(self, enrollment_id: int, grade: str, *, override: bool = False) -> str:
        """Persist a service-validated grade and return previous value."""
        ...


@runtime_checkable
class ReportPort(Protocol):
    """Storage contract for reports operations."""

    @abstractmethod
    def invalidate(self, offering_id: int, section_id: int | None = None) -> None:
        """Editing invalidates affected sign-off; report state follows remaining sections."""
        ...

    @abstractmethod
    def set_state(self, offering_id: int, state: str, section_id: int | None = None) -> None:
        """Persist a validated state transition."""
        ...

    @abstractmethod
    def report_id(self, offering_id: int) -> int:
        """Resolve a report FK behind the repository boundary."""
        ...

    @abstractmethod
    def set_report_date(self, offering_id: int, hijri_date: str) -> None:
        """DR5 stores Hijri text rather than an incorrectly labeled Gregorian date."""
        ...


@runtime_checkable
class RosterPort(Protocol):
    """Storage contract for roster operations."""

    @abstractmethod
    def roster_section_conflicts(self, section_id: int, numbers: list[str]) -> list[str]:
        """Check duplicate course enrollment without exposing another section's roster."""
        ...

    @abstractmethod
    def roster_name_conflicts(self, rows: list[dict]) -> list[str]:
        """Return conflicting identifiers only; do not disclose other student names."""
        ...

    @abstractmethod
    def import_roster(self, section_id: int, rows: list[dict]) -> int:
        """Upsert supplied students atomically; omitted rows are deliberately retained."""
        ...

    @abstractmethod
    def set_enrollment_status(self, enrollment_id: int, status: str) -> None:
        """Update only the status after service scope and state validation."""
        ...


@runtime_checkable
class AuditPort(Protocol):
    """Storage contract for audit operations."""

    @abstractmethod
    def audit(self, actor_id: int, offering_id: int, change: dict) -> None:
        """Append user/time/old/new and optional reopen reason, NFR8."""
        ...

    @abstractmethod
    def reopened_changes(self, offering_id: int) -> dict:
        """Return a bounded, readable summary after the latest audited reopening."""
        ...


@runtime_checkable
class Repository(Protocol):
    """The shared unit of work and its focused persistence collaborators."""

    identity: IdentityPort
    catalog: CatalogPort
    snapshots: SnapshotPort
    outcomes: OutcomePort
    improvements: ImprovementPort
    teaching: TeachingPort
    reports: ReportPort
    roster: RosterPort
    audit: AuditPort

    @abstractmethod
    def locked(self, offering_id: int) -> AbstractContextManager[None]:
        """Serialize one offering and roll back all participants on failure."""
        ...
