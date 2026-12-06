import sys, time, ctypes, subprocess, os
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")
from ctypes import wintypes
from gridtile import winutil as w
from gridtile.config import load_settings, save_settings
import clicktest, psutil

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
cfg = load_settings().normalized()
cfg.animate = False
cfg.include_minimized = False
cfg.monitor_scope = "current"
cfg.gap = 0
cfg.margin = 0
save_settings(cfg)
for p in psutil.process_iter(["name", "pid", "cmdline"]):
    try:
        nm = (p.info["name"] or "").lower()
        cl = p.info["cmdline"] or []
        if nm == "gridtile.exe" or (
                cl and cl[-1].lower() == "gridtile" and "-m" in cl):
            p.kill()
    except Exception:
        pass
time.sleep(1.1)
subprocess.Popen([os.path.expandvars(
    r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
time.sleep(5)
# close leftover demos, then four fresh
for p in psutil.process_iter(["name", "pid"]):
    try:
        if (p.info["name"] or "").lower() in ("mspaint.exe", "notepad.exe"):
            p.kill()
    except Exception:
        pass
time.sleep(1)
procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
time.sleep(9)
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
btns = []
paints = []


def cb(h, l):
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value == "GridTileWinButton" and u.IsWindowVisible(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        btns.append((int(h), (r.left, r.top, r.right, r.bottom)))
    if b.value == "MSPaintApp" and u.IsWindowVisible(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        paints.append((int(h), (r.left, r.top, r.right, r.bottom)))
    return True


u.EnumWindows(EnumProc(cb), 0)
print("paints before:", len(paints))
tgt = next(h for h, r in btns if r[0] >= 0 and r[0] < 1920)
clicktest.click(tgt)
time.sleep(2.0)
btns2, paints2 = [], []


def cb2(h, l):
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value == "GridTileWinButton" and u.IsWindowVisible(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        btns2.append((int(h), (r.left, r.top, r.right, r.bottom)))
    if b.value == "MSPaintApp" and u.IsWindowVisible(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        paints2.append((int(h), (r.left, r.top, r.right, r.bottom)))
    return True


u.EnumWindows(EnumProc(cb2), 0)
print("paints after:", [r for _h, r in paints2])
print("btns after:", [r for _h, r in btns2])
log = os.path.expandvars(r"%APPDATA%\GridTile\gridtile.log")
print("log:", [l.strip()[-40:] for l in
               open(log, encoding="utf-8", errors="replace").readlines()][-1:])
for p in procs:
    p.terminate()
