"""Kill every GridTile python process (all of them), then start exactly one."""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import psutil  # noqa: E402

me = os.getpid()
killed = []
for p in psutil.process_iter(["pid", "name", "cmdline"]):
    try:
        cl = " ".join(p.info["cmdline"] or []).lower()
        if p.pid != me and ("-m gridtile" in cl or "gridtile.app" in cl
                           or "gridtile\\app.py" in cl
                           or (p.info["name"] or "").lower() == "gridtile.exe"):
            p.terminate()
            killed.append(p.pid)
    except Exception:
        pass
print("killed:", killed)
time.sleep(1.5)
subprocess.Popen([sys.executable, "-u", "-m", "gridtile"], cwd=ROOT,
                 creationflags=0x00000010)
time.sleep(5)
alive = []
for p in psutil.process_iter(["pid", "cmdline"]):
    try:
        cl = " ".join(p.info["cmdline"] or []).lower()
        if "-m gridtile" in cl:
            alive.append(p.info["pid"])
    except Exception:
        pass
print("resident pids:", alive)
