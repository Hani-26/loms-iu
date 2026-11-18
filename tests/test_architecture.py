"""Guard downward dependency rules and prevent accidental binary-float rounding."""
import ast
from pathlib import Path


def test_layer_import_rules():
    forbidden = {"domain": ("django", "repository", "services", "presentation"), "repository": ("domain", "services", "presentation"), "services": ("presentation",), "presentation": ("repository",)}
    for layer, imports in forbidden.items():
        for path in Path(layer).rglob("*.py"):
            if "migrations" in path.parts or "management" in path.parts:
                continue  # Django CLI registration is a composition-root adapter.
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else ([a.name for a in node.names] if isinstance(node, ast.Import) else [])
                assert not any(name.split(".")[0] in imports for name in names), path


def test_no_python_round_in_calculations():
    for path in Path("domain").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            assert not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("round", "float")), path
