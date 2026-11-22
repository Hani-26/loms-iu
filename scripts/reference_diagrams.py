"""Django schema and application class diagram assembly."""

import ast
from pathlib import Path
from collections.abc import Iterator
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import models
from scripts.reference_source import declared_classes, annotated_fields, class_lines, is_enum

ROOT = Path(__file__).resolve().parents[1]
FIELD_TYPES = {
    "BigAutoField": "int",
    "AutoField": "int",
    "CharField": "str",
    "TextField": "str",
    "DecimalField": "Decimal",
    "BooleanField": "bool",
    "DateTimeField": "datetime",
    "DateField": "date",
    "PositiveSmallIntegerField": "int",
    "PositiveBigIntegerField": "int",
    "JSONField": "JSON",
}

COMPOSITION_OWNERS = {
    "UserRole": "user",
    "Section": "offering",
    "Outcome": "offering",
    "Report": "offering",
    "NarrativeSection": "report",
    "Assessment": "section",
    "Question": "assessment",
    "Enrollment": "section",
    "Mark": "enrollment",
    "QuestionOutcomeLink": "question",
    "Notification": "section",
}

MODEL_OPERATIONS = {
    "Question": ("  +outcomes: ManyToMany[Outcome] via QuestionOutcomeLink",),
    "User": (
        "  +set_password(raw_password: str): None",
        "  +check_password(raw_password: str): bool",
    ),
}

TEMPLATE_START = ("@startuml", "!pragma layout smetana")
UML_CONSTRAINTS = (
    "note as Constraints",
    "FK multiplicities describe persisted schema.",
    "Question requires 1..* links at the service boundary.",
    "Offering identity: course_code + hijri_year + semester.",
    "ORM save/full_clean are inherited; omitted from each box.",
    "end note",
)
SERVICE_RELATIONS = (
    "BaseService --> Repository : repository contract",
    "BaseService ..> DjangoRepository : default adapter",
    "ProvisionService --> ProvisionRepository",
    "AccountService --> AccountRepository",
    "AssignmentService --> StaffingRepository",
    "SnapshotRepository ..> CourseOffering",
    "AuditRepository ..> AuditEntry",
)
ENUM_RELATIONS = (
    "UserRole ..> Role",
    "Enrollment ..> Status",
    "Outcome ..> OutcomeDomain",
    "Assessment ..> AssessmentKind",
    "Report ..> ReportState",
)
DOMAIN_RELATIONS = (
    "Snapshot *-- Group",
    "Snapshot *-- Objective",
    "Group *-- Learner",
    "Group *-- Item",
    "OutcomeResult *-- Level",
    "OutcomeResult --> Objective",
    "GradeUpdate --> Learner",
    "MarkImportPlan o-- Learner",
    "MarkImportPlan o-- Item",
)


def model_relation(model_name: str, field: models.ForeignKey) -> str:
    """Describe ownership and multiplicity for one Django relationship."""
    target = field.remote_field.model.__name__
    if COMPOSITION_OWNERS.get(model_name) == field.name:
        relation = "*--"
    elif target == "Student":
        relation = "o--"
    else:
        relation = "--"
    left = "0..1" if field.null else "1"
    right = "0..1" if field.one_to_one else "0..*"
    return f'{target} "{left}" {relation} "{right}" {model_name} : {field.name}'


def model_lines(model: type[models.Model], relations: list[str]) -> Iterator[str]:
    """Emit the persisted fields while collecting associations for the package footer."""
    name = model.__name__
    yield f"class {name} {{"
    for field in model._meta.local_fields:
        if isinstance(field, models.ForeignKey):
            field_type = field.remote_field.model.__name__
            relations.append(model_relation(name, field))
        else:
            orm_type = field.get_internal_type()
            field_type = FIELD_TYPES.get(orm_type, orm_type)
        yield f"  +{field.name}: {field_type}{'?' if field.null else ''}"
    yield from MODEL_OPERATIONS.get(name, ())
    yield "}"


def repository_relations() -> Iterator[str]:
    """Read composed repositories from the declared fields of DjangoRepository."""
    facade = next(
        node
        for node in declared_classes(ROOT / "repository/access.py")
        if node.name == "DjangoRepository"
    )
    for member in annotated_fields(facade):
        yield f"DjangoRepository *-- {ast.unparse(member.annotation)} : {member.target.id}"


def application_lines() -> Iterator[str]:
    """Include application services and repositories in the structural class diagram."""
    services = sorted((ROOT / "services").glob("*.py"))
    repositories = [
        path
        for path in sorted((ROOT / "repository").glob("*.py"))
        if path.name not in {"models.py", "__init__.py"}
    ]
    for path in [*services, *repositories]:
        for node in declared_classes(path):
            yield from class_lines(node)


def class_diagram(domain_classes: list[ast.ClassDef]) -> Iterator[str]:
    """Assemble the model, application and enumeration packages in diagram order."""
    yield from TEMPLATE_START
    yield from (
        "set namespaceSeparator none",
        "skinparam classAttributeIconSize 0",
        "skinparam dpi 100",
        "hide empty methods",
    )
    yield 'package "Persisted domain model (repository.models)" {'
    relations = []
    for model in (get_user_model(), *apps.get_app_config("repository").get_models()):
        yield from model_lines(model, relations)
    yield "}"
    yield from relations
    yield from UML_CONSTRAINTS
    yield 'package "Application services and repositories" {'
    yield from application_lines()
    yield "}"
    yield from SERVICE_RELATIONS
    yield from repository_relations()
    yield 'package "Pure validation and grade commands" {'
    for node in domain_classes:
        if node.name in {"MarkImportPlan", "SubmissionIssue", "GradeUpdate", "OverallScore"}:
            yield from class_lines(node)
    yield "}"
    yield 'package "Enumerations (domain.objects)" {'
    for node in domain_classes:
        if is_enum(node):
            yield from class_lines(node)
    yield "}"
    yield from ENUM_RELATIONS
    yield "@enduml"


def domain_diagram(domain_classes: list[ast.ClassDef]) -> Iterator[str]:
    """Describe domain objects and their relationships independent of Django models."""
    yield from TEMPLATE_START
    yield "skinparam classAttributeIconSize 0"
    for node in domain_classes:
        yield from class_lines(node)
    yield from DOMAIN_RELATIONS
    yield "@enduml"
