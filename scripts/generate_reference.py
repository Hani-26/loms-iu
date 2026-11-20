"""Generate class diagrams and API reference from the implemented Python classes."""
import ast
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import models
from django.apps import apps


def signature(node: ast.FunctionDef) -> str:
    """Emit actual annotated operation parameters and return type."""
    args = [f"{a.arg}: {ast.unparse(a.annotation) if a.annotation else 'Any'}" for a in node.args.args if a.arg not in ("self", "cls")]
    return f"{node.name}({', '.join(args)}): {ast.unparse(node.returns) if node.returns else 'Any'}"


def ast_classes(path: Path) -> list[str]:
    """Extract every declared attribute and operation for domain/service classes."""
    result = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        enum = any(isinstance(base, ast.Name) and base.id == "StrEnum" for base in node.bases)
        result.append(f"{'enum' if enum else 'class'} {node.name} {{")
        for member in node.body:
            if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name):
                result.append(f"  +{member.target.id}: {ast.unparse(member.annotation)}")
            elif enum and isinstance(member, ast.Assign):
                result.append(f"  {member.targets[0].id} = {ast.literal_eval(member.value)}")
            elif isinstance(member, ast.FunctionDef):
                visibility = "-" if member.name.startswith("_") and member.name != "__init__" else "+"
                result.append(f"  {visibility}{signature(member)}")
        result.append("}")
        for base in node.bases:
            if isinstance(base, ast.Name) and base.id.endswith("Service"):
                result.append(f"{base.id} <|-- {node.name}")
    return result


def generate() -> None:
    """Regenerate diagrams and docstring reference; source remains the single code model."""
    diagram = ["@startuml", "!pragma layout smetana", "set namespaceSeparator none", "skinparam classAttributeIconSize 0", "skinparam dpi 100", "hide empty methods", "package \"Persisted domain model (repository.models)\" {"]
    relations = []
    types = {"BigAutoField": "int", "AutoField": "int", "CharField": "str", "TextField": "str", "DecimalField": "Decimal", "BooleanField": "bool", "DateTimeField": "datetime", "DateField": "date", "PositiveSmallIntegerField": "int", "PositiveBigIntegerField": "int", "JSONField": "JSON"}
    all_models = [get_user_model(), *apps.get_app_config("repository").get_models()]
    for model in all_models:
        diagram.append(f"class {model.__name__} {{")
        for field in model._meta.local_fields:
            if isinstance(field, models.ForeignKey):
                target = field.remote_field.model.__name__
                diagram.append(f"  +{field.name}: {target}{'?' if field.null else ''}")
                many = "0..1" if field.one_to_one else "0..*"
                owners = {"UserRole": "user", "Section": "offering", "Outcome": "offering", "Report": "offering", "NarrativeSection": "report", "Assessment": "section", "Question": "assessment", "Enrollment": "section", "Mark": "enrollment", "QuestionOutcomeLink": "question", "Notification": "section"}
                relation = "*--" if owners.get(model.__name__) == field.name else ("o--" if target == "Student" else "--")
                relations.append(f'{target} "{ "0..1" if field.null else "1" }" {relation} "{many}" {model.__name__} : {field.name}')
            else:
                extra = "?" if field.null else ""
                diagram.append(f"  +{field.name}: {types.get(field.get_internal_type(), field.get_internal_type())}{extra}")
        if model.__name__ == "Question":
            diagram.append("  +outcomes: ManyToMany[Outcome] via QuestionOutcomeLink")
        if model.__name__ == "User":
            diagram.extend(["  +set_password(raw_password: str): None", "  +check_password(raw_password: str): bool"])
        diagram.append("}")
    diagram.extend(["}", *relations, 'note as Constraints', 'FK multiplicities describe persisted schema.', 'Question requires 1..* links at the service boundary.', 'Offering identity: course_code + hijri_year + semester.', 'ORM save/full_clean are inherited; omitted from each box.', 'end note'])
    diagram.append('package "Application services and repositories" {')
    repository_paths = [path for path in sorted((ROOT / "repository").glob("*.py"))
                        if path.name not in {"models.py", "__init__.py"}]
    for path in [*sorted((ROOT / "services").glob("*.py")), *repository_paths]:
        if path.name == "exporting.py":
            # ArabicParagraph is rendering infrastructure; included in supplemental DTO/render diagram.
            lines = ast_classes(path)
            start = lines.index("class ExportService {")
            diagram.extend(lines[start:])
        else:
            diagram.extend(ast_classes(path))
    diagram.extend(["}", "BaseService --> DjangoRepository : repository", "ProvisionService --> ProvisionRepository", "AccountService --> AccountRepository", "AssignmentService --> AccountRepository", "SnapshotRepository ..> CourseOffering", "AuditRepository ..> AuditEntry"])
    composition = ast.parse((ROOT / "repository/access.py").read_text(encoding="utf-8"))
    repository_class = next(node for node in composition.body if isinstance(node, ast.ClassDef))
    for member in repository_class.body:
        if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name):
            diagram.append(f"DjangoRepository *-- {ast.unparse(member.annotation)} : {member.target.id}")
    enums = ast_classes(ROOT / "domain/objects.py")
    enum_lines, active = [], False
    for line in enums:
        if line.startswith("enum "):
            active = True
        if active:
            enum_lines.append(line)
        if line == "}":
            active = False
    diagram.extend(['package "Enumerations (domain.objects)" {', *enum_lines, "}", "UserRole ..> Role", "Enrollment ..> Status", "Outcome ..> OutcomeDomain", "Assessment ..> AssessmentKind", "Report ..> ReportState", "@enduml"])
    (ROOT / "docs/diagrams/classes.puml").write_text("\n".join(diagram) + "\n", encoding="utf-8")
    objects = ["@startuml", "!pragma layout smetana", "skinparam classAttributeIconSize 0", *ast_classes(ROOT / "domain/objects.py"), "Snapshot *-- Group", "Snapshot *-- Objective", "Group *-- Learner", "Group *-- Item", "OutcomeResult *-- Level", "OutcomeResult --> Objective", "@enduml"]
    (ROOT / "docs/diagrams/domain_objects.puml").write_text("\n".join(objects) + "\n", encoding="utf-8")
    reference = ["# API and module reference", "", "Generated by `python scripts/generate_reference.py` from source docstrings and signatures. No REST API is added: the SRS requires browser interactions.", ""]
    for directory in ("domain", "repository", "services", "presentation", "config"):
        for path in sorted((ROOT / directory).glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            reference.extend([f"## `{path.relative_to(ROOT).as_posix()}`", "", ast.get_docstring(tree) or "Package initialization.", ""])
            for node in tree.body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    name = signature(node) if isinstance(node, ast.FunctionDef) else node.name
                    reference.extend([f"### `{name}`", "", ast.get_docstring(node) or "Django schema declaration.", ""])
                    if isinstance(node, ast.ClassDef):
                        for method in node.body:
                            if isinstance(method, ast.FunctionDef):
                                reference.extend([f"- `{signature(method)}` — {ast.get_docstring(method) or 'Inherited framework hook.'}"])
                        reference.append("")
    (ROOT / "docs/API_REFERENCE.md").write_text("\n".join(reference), encoding="utf-8")


if __name__ == "__main__":
    generate()
