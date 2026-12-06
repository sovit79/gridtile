r"""Run the test suite without pytest.

    python scripts\test.py            # everything
    python scripts\test.py layout     # modules matching "layout"

The tests are plain functions named ``test_*`` that use bare ``assert``, which
keeps them runnable by pytest too. This loader exists because this machine has
no pytest installed, and a test suite nobody can run is a test suite that rots.
"""

from __future__ import annotations

import importlib.util
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
sys.path.insert(0, ROOT)


def load(path: str):
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: list[str]) -> int:
    wanted = [arg.lower() for arg in argv]
    files = sorted(f for f in os.listdir(TESTS)
                   if f.startswith("test_") and f.endswith(".py")
                   and (not wanted or any(w in f.lower() for w in wanted)))
    if not files:
        print(f"no test files matched {argv}")
        return 1

    passed = 0
    failed: list[tuple[str, str]] = []
    for filename in files:
        path = os.path.join(TESTS, filename)
        try:
            module = load(path)
        except Exception:
            failed.append((filename, traceback.format_exc()))
            print(f"{filename}: IMPORT ERROR")
            continue

        names = [n for n in vars(module) if n.startswith("test_")]
        if not names:
            print(f"{filename}: no test_ functions")
            continue
        for name in sorted(names):
            func = getattr(module, name)
            if not callable(func):
                continue
            try:
                func()
                passed += 1
            except Exception:
                failed.append((f"{filename}::{name}", traceback.format_exc()))
                print(f"  FAIL {name}")
        print(f"{filename}: {len(names)} test(s)")

    print(f"\n{passed} passed, {len(failed)} failed")
    for label, tb in failed:
        print(f"\n--- {label} ---\n{tb}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
