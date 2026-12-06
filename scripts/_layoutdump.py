import sys, time, ctypes
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
from ctypes import wintypes
u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
rows = []


def cb(h, l):
    if not u.IsWindowVisible(h):
        return True
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value in ("GridTileTestHost", "MSPaintApp", "GridTileWinButton"):
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        rows.append((b.value, int(h), pid.value,
                     (r.left, r.top, r.right, r.bottom)))
    return True


u.EnumWindows(EnumProc(cb), 0)
hosts = [x for x in rows if x[0] == "GridTileTestHost"]
btns = [x for x in rows if x[0] == "GridTileWinButton"]
pnt = [x for x in rows if x[0] == "MSPaintApp"]
print("testhosts:")
for h in hosts:
    print("  ", h[1], h[3])
print("paints:")
for h in pnt:
    print("  ", h[1], h[3])
print("buttons:")
for h in btns:
    print("  ", h[1], h[3])
