"""Restart the resident app with deterministic settings for live testing."""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import psutil  # noqa: E402

cfg_dir = os.path.join(os.environ["APPDATA"], "GridTile")
bak = os.path.join(cfg_dir, "config.json.bak-user")
cur = os.path.join(cfg_dir, "config.json")
base = json.load(open(bak, encoding="utf-8")) if os.path.exists(bak) else {}
base.update({"monitor_scope": "all", "animate": False, "show_preview": False,
             "order": "title", "pin_focused": False, "window_buttons": True,
             "show_floating_button": True, "include_minimized": False})
os.makedirs(cfg_dir, exist_ok=True)
json.dump(base, open(cur, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("config written")

for p in psutil.process_iter(["pid", "name", "cmdline"]):
    try:
        nm = (p.info["name"] or "").lower()
        cl = " ".join(p.info["cmdline"] or []).lower()
        if (nm == "gridtile.exe" or "-m gridtile" in cl) and p.pid != os.getpid():
            p.terminate()
            print("killed", p.pid, nm)
    except Exception:
        pass
time.sleep(1.2)
subprocess.Popen([sys.executable, "-u", "-m", "gridtile"], cwd=ROOT,
                 creationflags=0x00000010)
time.sleep(5)
print("resident restarted")
