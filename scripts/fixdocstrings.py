r"""Make module docstrings raw when they contain Windows paths.

    python scripts\fixdocstrings.py

`python scripts\selfcheck.py` inside a normal docstring is an invalid escape
sequence, which Python 3.12+ warns about. Prefixing the docstring with `r` keeps
the usage line readable and silences the warning.
"""

from __future__ import annotations

import ast
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    changed: list[str] = []
    for pattern in ("scripts/*.py", "gridtile/*.py", "tests/*.py"):
        for path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
            doc = ast.get_docstring(ast.parse(source)) or ""
            if "\\" not in doc:
                continue
            if source.startswith(('r"""', "r'''")):
                continue
            if source.startswith(('"""', "'''")):
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("r" + source)
                changed.append(os.path.relpath(path, ROOT))
    for name in changed:
        print(f"raw docstring: {name}")
    print(f"{len(changed)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
