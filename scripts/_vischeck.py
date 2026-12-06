import sys, time, ctypes, subprocess, os
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")
from ctypes import wintypes
from gridtile import winutil as w
import psutil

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
time.sleep(1.2)
subprocess.Popen([r"C:\Python313\python.exe", "-u", "-m", "gridtile"],
                 cwd=r"C:\Users\sovit\Downloads\gridtile",
                 creationflags=0x00000010)
time.sleep(5)
procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(2)]
time.sleep(8)
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
btns = []


def cb(h, l):
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value == "GridTileWinButton" and u.IsWindowVisible(h):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        btns.append((int(h), (r.left, r.top, r.right, r.bottom)))
    return True


u.EnumWindows(EnumProc(cb), 0)
print("btns:", btns)
if btns:
    u.keybd_event(0x5B, 0, 0, 0)
    u.keybd_event(0x2C, 0, 0, 0)
    u.keybd_event(0x2C, 0, 2, 0)
    u.keybd_event(0x5B, 0, 2, 0)
    time.sleep(1.1)
    from PIL import ImageGrab
    im = ImageGrab.grabclipboard().convert("RGB")
    ox = u.GetSystemMetrics(76)
    oy = u.GetSystemMetrics(77)
    for h, r in btns:
        if r[0] < -500 or r[0] > 2600:
            continue
        crop = im.crop((r[0] - ox, r[1] - oy, r[2] - ox, r[3] - oy))
        px = crop.load()
        dark = sum(1 for y in range(crop.height) for x in range(crop.width)
                   if sum(px[x, y]) < 150)
        print("btn", r, "dark:", dark)
for p in procs:
    p.terminate()
