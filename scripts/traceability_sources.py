"""Validate implementation/test declarations without importing application code."""

import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def declaration(path: Path, symbol: str) -> ast.AST:
    """Resolve a real Python declaration, including class-qualified test methods."""
    node = ast.parse(path.read_text(encoding="utf-8"))
    for part in symbol.split("."):
        members = getattr(node, "body", ())
        node = next(
            (
                item
                for item in members
                if isinstance(item, (ast.ClassDef, ast.FunctionDef)) and item.name == part
            ),
            None,
        )
        if node is None:
            raise ValueError(f"Missing declaration: {path.relative_to(ROOT)}#{symbol}")
    return node


def source_path(reference: dict) -> Path:
    """Reject missing or out-of-project implementation/test references."""
    path = (ROOT / reference["path"]).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Invalid source path: {reference['path']}")
    return path


def named_route(node: ast.AST, name: str) -> bool:
    """Recognize only a path call with the requested literal route name."""
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
        return False
    if node.func.id != "path":
        return False
    return any(route_keyword(item, name) for item in node.keywords)


def route_keyword(item: ast.keyword, name: str) -> bool:
    """Match a named path argument without evaluating source expressions."""
    return item.arg == "name" and isinstance(item.value, ast.Constant) and item.value.value == name


def route_handler(route: ast.Call) -> ast.AST:
    """Unwrap the existing class-view factory or retain a function handler."""
    handler = route.args[1]
    if isinstance(handler, ast.Call) and isinstance(handler.func, ast.Attribute):
        if handler.func.attr != "as_view":
            raise ValueError("Expected the framework class view factory.")
        return handler.func.value
    return handler


def import_providers(tree: ast.Module, symbol: str) -> list[str]:
    """Resolve the declared local alias against explicit from-import statements."""
    root, *members = symbol.split(".")
    providers = []
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        for alias in node.names:
            if (alias.asname or alias.name) == root:
                providers.append(".".join([node.module, alias.name, *members]))
    return providers


def unique_framework_route(tree: ast.Module, name: str) -> ast.Call:
    """Resolve one unambiguous path declaration with a callable argument."""
    routes = [node for node in ast.walk(tree) if named_route(node, name)]
    if len(routes) != 1 or len(routes[0].args) < 2:
        raise ValueError(f"Missing or ambiguous framework route: {name}")
    return routes[0]


def validate_framework_route(tree: ast.Module, reference: dict) -> None:
    """Require the named route to use the declared imported framework handler."""
    route = unique_framework_route(tree, reference["route_name"])
    if ast.unparse(route_handler(route)) != reference["symbol"]:
        raise ValueError(f"Framework route handler changed: {reference['route_name']}")
    if import_providers(tree, reference["symbol"]) != [reference["provider"]]:
        raise ValueError(f"Framework import changed: {reference['symbol']}")


def validate_source(reference: dict) -> None:
    """Check declared Python/JavaScript functions and externally supplied route bindings."""
    path = source_path(reference)
    symbol = reference["symbol"]
    kind = reference["kind"]
    if kind == "python":
        declaration(path, symbol)
    elif kind == "javascript":
        if not re.search(
            r"\bfunction\s+" + re.escape(symbol) + r"\s*\(", path.read_text(encoding="utf-8")
        ):
            raise ValueError(f"Missing JavaScript function: {symbol}")
    elif kind == "external-route":
        tree = ast.parse(path.read_text(encoding="utf-8"))
        validate_framework_route(tree, reference)
    else:
        raise ValueError(f"Unsupported reference kind: {kind}")


def validate_test_reference(reference: dict) -> None:
    """Require an actual named test function for a regression reference."""
    node = declaration(source_path(reference), reference["symbol"])
    if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
        raise ValueError("Regression evidence must name a real test function.")
