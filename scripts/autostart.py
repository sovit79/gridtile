r"""Register or unregister GridTile as a per-user startup app.

Uses the HKCU Run key (no admin rights needed) and launches pythonw.exe so no
console window follows the app around.

    python scripts\\autostart.py            # install
    python scripts\\autostart.py --remove   # uninstall
    python scripts\\autostart.py --status   # check
"""

from __future__ import annotations

import argparse
import os
import sys

VALUE_NAME = "GridTile"


def repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gui_python() -> str:
    """pythonw.exe next to the running interpreter, falling back to python.exe."""
    home = os.path.dirname(os.path.abspath(sys.executable))
    pythonw = os.path.join(home, "pythonw.exe")
    return pythonw if os.path.exists(pythonw) else sys.executable


def command() -> str:
    """A command line that works whether GridTile is installed or run from the repo."""
    try:
        import gridtile  # noqa: F401

        module = "-m gridtile"
    except Exception:
        module = f'-m gridtile'
    return f'"{gui_python()}" {module}'


def install() -> tuple[bool, str]:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command())
        return (True, f"startup entry added: {command()}")
    except OSError as exc:
        return (False, f"failed to write the Run key: {exc!r}")


def remove() -> tuple[bool, str]:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, VALUE_NAME)
        return (True, "startup entry removed")
    except FileNotFoundError:
        return (True, "no startup entry was present")
    except OSError as exc:
        return (False, f"failed to remove the Run key value: {exc!r}")


def status() -> tuple[bool, str]:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, VALUE_NAME)
        return (True, f"installed: {value}")
    except FileNotFoundError:
        return (False, "not installed")
    except OSError as exc:
        return (False, f"could not read the Run key: {exc!r}")


def main(argv: list[str] | None = None) -> int:
    if sys.platform != "win32":
        print("autostart is Windows only.")
        return 2

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true", help="delete the entry")
    parser.add_argument("--status", action="store_true", help="report only")
    args = parser.parse_args(argv)

    # Make sure the repo is importable when run straight from a clone.
    sys.path.insert(0, repo_root())

    if args.status:
        ok, message = status()
    elif args.remove:
        ok, message = remove()
    else:
        ok, message = install()
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
