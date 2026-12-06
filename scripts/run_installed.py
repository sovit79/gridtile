"""Run the *installed* GridTile and verify the one-button contract on it."""
import os
import subprocess
import sys
import time

import psutil

INSTALLED = os.path.expandvars(r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")


def main() -> int:
    me = os.getpid()
    for p in psutil.process_iter(["pid", "name", "exe"]):
        try:
            if p.pid == me:
                continue
            exe = (p.info.get("exe") or "").lower()
            if "gridtile\\gridtile.exe" in exe or "dist\\gridtile\\gridtile.exe" in exe:
                p.kill(); print("killed old instance", p.pid)
            cl = " ".join(p.cmdline()).lower() if hasattr(p, "cmdline") else ""
            if "-m gridtile" in cl and "python" in cl and p.pid != me:
                p.kill(); print("killed python instance", p.pid)
        except Exception:
            pass
    time.sleep(1)
    print("installed exe exists:", os.path.exists(INSTALLED))
    subprocess.Popen([INSTALLED])
    time.sleep(5)
    from selfcheck import count_by_class, GRIDTILE_CLASSES
    found = count_by_class(GRIDTILE_CLASSES)
    print("windows:", found)
    return 0 if found.get("GridTileButton") else 1


if __name__ == "__main__":
    raise SystemExit(main())
