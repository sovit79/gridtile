r"""Static checks over the repo: syntax warnings and unused imports.

    python scripts\lint.py

Two passes, both cheap and both aimed at real rot:

  * compile every module with warnings escalated to errors, which catches the
    invalid escape sequences that Windows paths inside docstrings produce;
  * an AST pass for imports that are bound but never referenced. ``__init__.py``
    is exempt because re-exporting is its job, and ``# noqa`` is honoured.

Unlike a grep for "name appears once", the AST pass understands aliases,
attribute access, annotations and strings, so it does not invent problems.
"""

from __future__ import annotations

import ast
import glob
import os
import py_compile
import sys
import tempfile
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERNS = ("scripts/*.py", "gridtile/*.py", "tests/*.py")


def python_files() -> list[str]:
    found: list[str] = []
    for pattern in PATTERNS:
        found.extend(sorted(glob.glob(os.path.join(ROOT, pattern))))
    return found


def compile_checks(path: str) -> list[str]:
    """Return warnings-as-errors produced by compiling *path*."""
    problems: list[str] = []
    with tempfile.NamedTemporaryFile(suffix=".pyc", delete=False) as handle:
        target = handle.name
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            try:
                py_compile.compile(path, cfile=target, doraise=True)
            except warnings.WarningMessage as exc:  # pragma: no cover
                problems.append(str(exc))
            except Exception as exc:  # noqa: BLE001 - this is the report path
                text = str(exc)
                # py_compile wraps the original warning text; keep it readable.
                problems.append(f"{type(exc).__name__}: {text}"[:200])
    finally:
        try:
            os.unlink(target)
        except OSError:
            pass
    return problems


def unused_imports(path: str, source: str) -> list[str]:
    tree = ast.parse(source, filename=path)
    if os.path.basename(path) == "__init__.py":
        return []

    # Names bound by imports, with the line they arrived on.
    bound: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound[(alias.asname or alias.name).split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue                # `annotations` is never referenced by name
            for alias in node.names:
                if alias.name == "*":
                    return []          # cannot reason about star imports
                bound[alias.asname or alias.name] = node.lineno

    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            pass                        # the base is an ast.Name, already caught
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            # String annotations: "MonitorInfo" or "list[MonitorInfo]".
            for word in node.value.replace("[", " ").replace("]", " ") \
                                   .replace(",", " ").split():
                used.add(word.split(".")[-1])

    # __all__ entries count as uses.
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    for element in getattr(node.value, "elts", []):
                        if isinstance(element, ast.Constant):
                            used.add(str(element.value))

    lines = source.splitlines()
    problems = []
    for name, lineno in bound.items():
        if name in used:
            continue
        window = "\n".join(lines[max(0, lineno - 3):lineno])
        if "noqa" in window:
            continue
        problems.append(f"{os.path.relpath(path, ROOT)}:{lineno}: "
                        f"unused import '{name}'")
    return problems


def main() -> int:
    problems: list[str] = []
    for path in python_files():
        try:
            problems.extend(compile_checks(path))
            with open(path, encoding="utf-8") as handle:
                problems.extend(unused_imports(path, handle.read()))
        except SyntaxError as exc:
            problems.append(f"{os.path.relpath(path, ROOT)}: SyntaxError: {exc}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{os.path.relpath(path, ROOT)}: "
                            f"{type(exc).__name__}: {exc}")

    for problem in problems:
        print("  " + problem)
    if problems:
        print(f"{len(problems)} problem(s)")
        return 1
    print("clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
