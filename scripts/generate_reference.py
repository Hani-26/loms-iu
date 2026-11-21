"""Generate the UML class diagrams and API reference from current Python declarations."""

import ast
import os
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django

django.setup()
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import models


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
)


def signature(node: ast.FunctionDef) -> str:
    """Format the operation parameters and return annotation for the generated reference."""
    args = [
        f"{arg.arg}: {ast.unparse(arg.annotation) if arg.annotation else 'Any'}"
        for arg in node.args.args
        if arg.arg not in ("self", "cls")
    ]
    returns = ast.unparse(node.returns) if node.returns else "Any"
    return f"{node.name}({', '.join(args)}): {returns}"


def parse_module(path: Path) -> ast.Module:
    """Read Python source without importing the application module."""
    return ast.parse(path.read_text(encoding="utf-8"))


def is_enum(node: ast.ClassDef) -> bool:
    """Recognize the domain's string enumerations."""
    return any(isinstance(base, ast.Name) and base.id == "StrEnum" for base in node.bases)


def declared_classes(path: Path) -> Iterator[ast.ClassDef]:
    """Return classes declared at module scope, in source order."""
    return (node for node in parse_module(path).body if isinstance(node, ast.ClassDef))


def annotated_fields(node: ast.ClassDef) -> Iterator[ast.AnnAssign]:
    """Yield simple annotated attributes declared in the class body."""
    return (
        member
        for member in node.body
        if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name)
    )


def class_lines(node: ast.ClassDef) -> Iterator[str]:
    """Translate a class definition, its members and its service inheritance to UML."""
    enum = is_enum(node)
    kind = (
        "interface"
        if any(isinstance(b, ast.Name) and b.id == "Protocol" for b in node.bases)
        else "class"
    )
    yield f"{'enum' if enum else kind} {node.name} {{"
    for member in node.body:
        if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name):
            yield f"  +{member.target.id}: {ast.unparse(member.annotation)}"
        elif enum and isinstance(member, ast.Assign):
            yield f"  {member.targets[0].id} = {ast.literal_eval(member.value)}"
        elif isinstance(member, ast.FunctionDef):
            private = member.name.startswith("_") and member.name != "__init__"
            yield f"  {'-' if private else '+'}{signature(member)}"
    yield "}"
    for base in node.bases:
        if not isinstance(base, ast.Name):
            continue
        if base.id.endswith("Port") or base.id == "Repository":
            yield f"{base.id} <|.. {node.name}"
        elif base.id.endswith("Service"):
            yield f"{base.id} <|-- {node.name}"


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


def module_reference(path: Path) -> Iterator[str]:
    """Describe one module, its public declarations, and its class methods."""
    tree = parse_module(path)
    yield from (
        f"## `{path.relative_to(ROOT).as_posix()}`",
        "",
        ast.get_docstring(tree) or "Package initialization.",
        "",
    )
    for node in tree.body:
        if not isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            continue
        name = node.name if isinstance(node, ast.ClassDef) else signature(node)
        yield from (
            f"### `{name}`",
            "",
            ast.get_docstring(node) or "Django schema declaration.",
            "",
        )
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, ast.FunctionDef):
                    description = ast.get_docstring(member) or "Inherited framework hook."
                    yield f"- `{signature(member)}` — {description}"
            yield ""


def api_reference() -> Iterator[str]:
    """Emit the complete module index in application layer order."""
    yield from (
        "# API and module reference",
        "",
        "Generated by `python scripts/generate_reference.py` from source docstrings and "
        "signatures. No REST API is added: the SRS requires browser interactions.",
        "",
    )
    for directory in ("domain", "repository", "services", "presentation", "config"):
        for path in sorted((ROOT / directory).glob("*.py")):
            yield from module_reference(path)


def write_diagram(name: str, lines: Iterable[str]) -> None:
    """Save one PlantUML source with a final newline for text editors."""
    (ROOT / "docs/diagrams" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate() -> None:
    """Regenerate the class diagram, domain diagram and API reference from one checkout."""
    domain_classes = list(declared_classes(ROOT / "domain/objects.py"))
    write_diagram("classes.puml", class_diagram(domain_classes))
    write_diagram("domain_objects.puml", domain_diagram(domain_classes))
    (ROOT / "docs/API_REFERENCE.md").write_text("\n".join(api_reference()), encoding="utf-8")


if __name__ == "__main__":
    generate()
