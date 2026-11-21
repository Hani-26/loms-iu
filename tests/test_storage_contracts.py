"""Storage interfaces stay implementable without ORM reads or missing operations."""

from copy import deepcopy
from dataclasses import asdict, replace
import importlib
import inspect

import pytest

from repository.access import DjangoRepository
from repository import contracts
from services.base import BaseService
from tests.test_domain import example


@pytest.mark.parametrize(
    "module,implementation,port",
    [
        ("identity", "IdentityRepository", "IdentityPort"),
        ("catalog", "CatalogRepository", "CatalogPort"),
        ("snapshots", "SnapshotRepository", "SnapshotPort"),
        ("outcomes", "OutcomeRepository", "OutcomePort"),
        ("improvements", "ImprovementRepository", "ImprovementPort"),
        ("teaching", "TeachingRepository", "TeachingPort"),
        ("reports", "ReportRepository", "ReportPort"),
        ("roster", "RosterRepository", "RosterPort"),
        ("audit", "AuditRepository", "AuditPort"),
        ("access", "DjangoRepository", "Repository"),
    ],
)
def test_storage_ports_have_real_signature_compatible_implementations(module, implementation, port):
    concrete = getattr(importlib.import_module("repository." + module), implementation)
    interface = getattr(contracts, port)
    assert isinstance(concrete(), interface)
    for name, declaration in vars(interface).items():
        if name.startswith("_") or not inspect.isfunction(declaration):
            continue
        method = getattr(concrete, name)
        # A missing override must not silently inherit a Protocol's declaration.
        assert method is not declaration, f"{implementation}.{name} has no implementation"
        expected = inspect.signature(declaration).parameters
        actual = inspect.signature(method).parameters
        assert list(actual) == list(expected), (implementation, name)
        for key in expected:
            assert actual[key].kind == expected[key].kind
            assert actual[key].default == expected[key].default


def test_service_reads_use_injected_non_orm_storage_without_database_access():
    class MemoryIdentity:
        def identity(self, user_id):
            if user_id != 1:
                raise PermissionError("Unknown memory identity")
            return {"id": 1, "role": "instructor", "additional_roles": ()}

        def report_names(self, user_ids):
            return {user_id: "Memory instructor" for user_id in user_ids}

    class MemorySnapshots:
        def __init__(self):
            self.data = asdict(example())

        def snapshot(self, offering_id):
            assert offering_id == self.data["id"]
            return deepcopy(self.data)

    class EmptyMemoryUnit(DjangoRepository):
        def __bool__(self):
            return False

    memory = MemorySnapshots()
    repository = replace(EmptyMemoryUnit(), identity=MemoryIdentity(), snapshots=memory)
    service = BaseService(repository)
    assert service.repository is repository
    assert service.actor(1).has_role("instructor")
    assert service.snapshot(1) == example()
    assert service.snapshot(1) == example()  # Mapping must not consume stored dictionaries.
    assert "groups" in memory.data
    with pytest.raises(PermissionError):
        service.actor(2)


def test_incomplete_explicit_storage_adapter_cannot_be_instantiated():
    class MissingIdentity(contracts.IdentityPort):
        pass

    with pytest.raises(TypeError, match="abstract"):
        MissingIdentity()
