import sys, time, ctypes, subprocess, os
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")
from ctypes import wintypes
from gridtile import winutil as w
import clicktest, psutil

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
for p in psutil.process_iter(["name", "pid", "cmdline"]):
    try:
        nm = (p.info["name"] or "").lower()
        cl = p.info["cmdline"] or []
        if nm in ("gridtile.exe", "mspaint.exe") or (
                cl and cl[-1].lower() == "gridtile" and "-m" in cl):
            p.kill()
    except Exception:
        pass
time.sleep(1.1)
subprocess.Popen([r"C:\Python313\python.exe", "-u", "-m", "gridtile"],
                 cwd=r"C:\Users\sovit\Downloads\gridtile",
                 creationflags=0x00000010)
time.sleep(4.5)
procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(2)]
time.sleep(7)
log = os.path.expandvars(r"%APPDATA%\GridTile\gridtile.log")
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def wins(cls):
    out = []

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(h, b, 64)
        if b.value == cls and u.IsWindowVisible(h):
            out.append(int(h))
        return True

    u.EnumWindows(EnumProc(cb), 0)
    return out


caps = wins("GridTileWinButton")
print("buttons:", len(caps))
n0 = len(open(log, encoding="utf-8", errors="replace").readlines())
clicktest.click(caps[0])
time.sleep(2.5)
clicktest.click(caps[0])
time.sleep(2.5)
print("log:", [l.strip()[-40:] for l in
               open(log, encoding="utf-8", errors="replace").readlines()[n0:]
               if l.strip()])
for p in procs:
    p.terminate()
