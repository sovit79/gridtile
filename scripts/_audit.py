import sys, time, ctypes, subprocess, os
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")
from ctypes import wintypes
from gridtile import winutil as w
import clicktest, psutil

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
btns = []
paints = []


def cb(h, l):
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if not u.IsWindowVisible(h):
        return True
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    if b.value == "GridTileWinButton":
        btns.append((int(h), (r.left, r.top, r.right, r.bottom)))
    if b.value == "MSPaintApp":
        paints.append((int(h), (r.left, r.top, r.right, r.bottom)))
    return True


u.EnumWindows(EnumProc(cb), 0)
print("paints:", [r for _h, r in paints])
print("btns:", sorted({r for _h, r in btns}))
for p in psutil.process_iter(["name", "pid"]):
    try:
        if (p.info["name"] or "").lower() == "mspaint.exe":
            p.kill()
    except Exception:
        pass
