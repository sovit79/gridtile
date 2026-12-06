"""Restart the built GridTile.exe cleanly and verify its windows appear."""
import os
import sys
import time

import psutil

ROOT = r"C:\Users\sovit\Downloads\gridtile"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def main() -> int:
    mine = os.getpid()
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            if p.pid == mine:
                continue
            cl = p.info["cmdline"] or []
            if p.info["pid"] == mine:
                continue
            args = " ".join(cl).lower()
            if "run_built" in args:
                continue
            if any(a.lower().endswith("gridtile") and "-m" in cl for a in cl) or \
               any(a.lower().endswith("gridtile.exe") for a in cl):
                p.kill()
                print("killed", p.pid, cl[:3])
        except Exception:
            pass
    time.sleep(1)
    import subprocess
    subprocess.Popen([os.path.join(ROOT, r"dist\GridTile\GridTile.exe")],
                     cwd=os.path.join(ROOT, r"dist\GridTile"))
    time.sleep(5)
    from selfcheck import count_by_class, GRIDTILE_CLASSES
    found = count_by_class(GRIDTILE_CLASSES)
    print("windows:", found)
    log = os.path.expandvars(r"%APPDATA%\GridTile\gridtile.log")
    with open(log, encoding="utf-8", errors="replace") as handle:
        print("".join(handle.readlines()[-3:]))
    return 0 if found.get("GridTileButton") else 1


if __name__ == "__main__":
    raise SystemExit(main())
