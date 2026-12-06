r"""Build a self-contained Windows binary tree with PyInstaller.

    python scripts\build_exe.py            # onedir (used by installer + MSIX)
    python scripts\build_exe.py --onefile  # single GridTile.exe for portable use

Output:
  dist/GridTile/GridTile.exe   onedir, fast start, installer/MSIX source
  dist/GridTile.exe            onefile, portable download

The app is pure stdlib + Pillow ctypes Win32, so no hooks beyond Pillow are
needed. --windowed keeps it console-less, matching the pythonw behaviour.
"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv: list[str]) -> int:
    onefile = "--onefile" in argv
    icon = os.path.join(ROOT, "assets", "gridtile.ico")
    entry = os.path.join(ROOT, "launcher.py")
    if not os.path.exists(icon):
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "make_icon.py")],
                       check=True)
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", "GridTile",
        "--icon", icon,
        "--paths", ROOT,
    ]
    cmd += ["--add-data",
            os.path.join(ROOT, "gridtile", "licensecheck.ps1") + ";."]
    cmd += ["--onefile" if onefile else "--onedir"]
    cmd += [entry]
    print("$", " ".join(cmd))
    result = subprocess.run(cmd, cwd=ROOT)
    target = (os.path.join(ROOT, "dist", "GridTile.exe") if onefile
              else os.path.join(ROOT, "dist", "GridTile", "GridTile.exe"))
    if result.returncode == 0:
        ok = os.path.exists(target)
        print("built:", target, "exists:", ok,
              "size:", os.path.getsize(target) if ok else "-")
        return 0 if ok else 1
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
