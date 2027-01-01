"""Check the layer boundaries described in AGENTS.md."""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXCEPTIONS_FILE = Path(__file__).with_name("architecture_exceptions.txt")
WEB_FRAMEWORKS = {"fastapi", "slowapi", "starlette"}


def layer_of(parts: tuple[str, ...]) -> str | None:
    """Return the layer in ``app/<modules|shared>/<name>/<layer>``, if any."""
    if parts[:2] == ("app", "core"):
        return "core"
    if len(parts) > 3 and parts[1] in {"modules", "shared"}:
        return parts[3]
    return None


def is_allowed(source: str, target: str) -> bool:
    """Tell whether the file ``source`` may import the dotted name ``target``."""
    source_parts = Path(source).parts
    target_parts = tuple(target.split("."))
    layer = layer_of(source_parts)
    package = target_parts[0]
    if package in sys.stdlib_module_names:
        return True

    is_internal = package == "app"
    target_layer = layer_of(target_parts)
    match layer:
        case "domain":
            is_shared_domain = target_parts[1] == "shared" and target_layer == "domain"
            return is_internal and (
                is_shared_domain or target_parts[:4] == source_parts[:4]
            )
        case "application":
            if is_internal:
                return target_layer in {"domain", "application"}
            return package == "loguru"
        case "infrastructure":
            return target_layer != "presentation" and package not in WEB_FRAMEWORKS
        case "presentation":
            # Composition is the only place that knows concrete adapters.
            if source_parts[-1] == "dependencies.py":
                return True
            return target_layer != "infrastructure" and package != "sqlalchemy"
        case "core":
            return not is_internal or target_parts[1] not in {"modules", "shared"}
    return True


def imported_names(path: Path) -> Iterator[tuple[str, str]]:
    """Yield each imported module and its full name, including the symbol."""
    package = path.relative_to(ROOT).parent.parts
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, alias.name
        elif isinstance(node, ast.ImportFrom):
            # Resolve relative imports so they cannot hide the target layer.
            base = package[: len(package) - node.level + 1] if node.level else ()
            module = ".".join((*base, *filter(None, [node.module])))
            for alias in node.names:
                yield module, f"{module}.{alias.name}"


def find_violations() -> set[str]:
    violations = set()
    for path in (ROOT / "app").rglob("*.py"):
        source = path.relative_to(ROOT).as_posix()
        for module, full_name in imported_names(path):
            if not is_allowed(source, full_name):
                violations.add(f"{source} -> {module}")
    return violations


def test_layers_only_import_what_they_may():
    known = {
        line
        for line in EXCEPTIONS_FILE.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    }
    found = find_violations()

    new = sorted(found - known)
    assert not new, "Imports that break the layers:\n" + "\n".join(new)
    fixed = sorted(known - found)
    assert not fixed, "Already fixed, remove from the exceptions:\n" + "\n".join(fixed)


@pytest.mark.parametrize(
    "source,target,expected",
    [
        ("domain/entities/a.py", "dataclasses.dataclass", True),
        ("domain/entities/a.py", "app.modules.demo.domain.enums.Status", True),
        ("domain/entities/a.py", "app.modules.other.domain.enums.Status", False),
        ("domain/exceptions.py", "app.shared.demo.domain.exceptions.Error", True),
        ("domain/exceptions.py", "app.shared.demo.application.a", False),
        ("domain/entities/a.py", "pydantic.BaseModel", False),
        ("application/use_cases/a.py", "app.modules.demo.domain.enums.Status", True),
        ("application/use_cases/a.py", "fastapi.HTTPException", False),
        ("application/use_cases/a.py", "app.modules.demo.infrastructure", False),
        ("application/use_cases/a.py", "app.core.config.settings", False),
        ("infrastructure/persistence/a.py", "sqlalchemy.select", True),
        ("infrastructure/persistence/a.py", "fastapi.HTTPException", False),
        ("presentation/http/routes/a.py", "app.modules.demo.infrastructure.b", False),
        (
            "presentation/http/dependencies.py",
            "app.modules.demo.infrastructure.b",
            True,
        ),
    ],
)
def test_layer_rules(source, target, expected):
    assert is_allowed(f"app/modules/demo/{source}", target) is expected
