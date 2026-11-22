"""Framework-free Python declaration inspection for UML and module reference."""

import ast
from pathlib import Path
from collections.abc import Iterator


def signature(node: ast.FunctionDef) -> str:
    """Format the operation parameters and return annotation for the generated reference."""
    args = [
        f"{arg.arg}: {ast.unparse(arg.annotation) if arg.annotation else 'Any'}"
        for arg in (*node.args.args, *node.args.kwonlyargs)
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
        yield from member_lines(member, enum)
    yield "}"
    yield from inheritance_lines(node)


def member_lines(member: ast.AST, enum: bool) -> Iterator[str]:
    """Render a field, enum value or operation using the existing UML visibility rules."""
    if isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name):
        visibility = "-" if member.target.id.startswith("_") else "+"
        yield f"  {visibility}{member.target.id}: {ast.unparse(member.annotation)}"
    elif enum and isinstance(member, ast.Assign):
        yield f"  {member.targets[0].id} = {ast.literal_eval(member.value)}"
    elif isinstance(member, ast.FunctionDef):
        private = member.name.startswith("_") and member.name != "__init__"
        yield f"  {'-' if private else '+'}{signature(member)}"


def inheritance_lines(node: ast.ClassDef) -> Iterator[str]:
    """Distinguish repository realization from service inheritance."""
    for base in node.bases:
        if not isinstance(base, ast.Name):
            continue
        if base.id.endswith("Port") or base.id == "Repository":
            yield f"{base.id} <|.. {node.name}"
        elif base.id.endswith("Service"):
            yield f"{base.id} <|-- {node.name}"
