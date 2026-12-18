"""The plugin is released apart from fmql: check the fmql it runs against has what it uses."""

from __future__ import annotations

import ast
import builtins
import importlib
from pathlib import Path

import fmql_semantic
from fmql.errors import FmqlError

PACKAGE_DIR = Path(fmql_semantic.__file__).parent


def _plugin_modules() -> list[tuple[Path, ast.Module]]:
    return [
        (path, ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        for path in sorted(PACKAGE_DIR.rglob("*.py"))
    ]


def _module_name(path: Path) -> str:
    relative = path.relative_to(PACKAGE_DIR.parent).with_suffix("")
    return ".".join(relative.parts).removesuffix(".__init__")


def test_every_name_the_plugin_imports_from_fmql_exists_in_the_installed_fmql():
    imported: list[tuple[str, str]] = []
    for _, tree in _plugin_modules():
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "fmql":
                imported.extend((node.module, alias.name) for alias in node.names)

    assert ("fmql.workspace", "Workspace") in imported  # the scan found something
    missing = []
    for module_name, name in imported:
        module = importlib.import_module(module_name)
        if not hasattr(module, name):
            try:
                importlib.import_module(f"{module_name}.{name}")  # `from fmql import submodule`
            except ImportError:
                missing.append(f"{module_name}.{name}")
    assert missing == []


def test_every_error_the_plugin_raises_is_an_fmql_error():
    raised: set[type] = set()
    for path, tree in _plugin_modules():
        namespace = vars(importlib.import_module(_module_name(path)))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
                continue
            if isinstance(node.exc.func, ast.Name):
                cls = namespace.get(node.exc.func.id, getattr(builtins, node.exc.func.id, None))
                if isinstance(cls, type) and cls.__module__ != "builtins":
                    raised.add(cls)

    assert {cls.__name__ for cls in raised} >= {
        "BackendUnavailableError",
        "ConfigError",
        "IndexNotFoundError",
        "IndexVersionError",
    }
    assert [cls for cls in raised if not issubclass(cls, FmqlError)] == []
