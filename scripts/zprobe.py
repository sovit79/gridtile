import sys, time, ctypes, subprocess
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
from ctypes import wintypes
from gridtile import winutil as w
u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
p = subprocess.Popen(["mspaint.exe"])
time.sleep(7)
pw = [x for x in w.list_windows(include_minimized=False)
      if "mspaint" in (x.process_name or "").lower()]
ph = pw[0].hwnd
caps = []
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def cb(h, l):
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value == "GridTileWinButton":
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        caps.append((int(h), pid.value, w.get_window_rect(int(h)),
                     bool(u.IsWindowVisible(int(h)))))
    return True


u.EnumWindows(EnumProc(cb), 0)
r = pw[0].rect
mine = [c for c in caps if c[2] and c[2][0] >= r[0] - 2
        and c[2][2] <= r[2] + 2 and abs(c[2][1] - r[1]) < 44]
print("paint", ph, r)
print("buttons on paint:", mine)
u.GetWindow.restype = ctypes.c_void_p
for bh, pid, br, vis in mine[:1]:
    prev = u.GetWindow(wintypes.HWND(bh), 2)   # GW_HWNDPREV
    nxt = u.GetWindow(wintypes.HWND(bh), 3)    # GW_HWNDNEXT
    print("button", bh, "prev:", int(prev) if prev else None,
          "next:", int(nxt) if nxt else None, "paint:", ph)
    ex = u.GetWindowLongW(wintypes.HWND(bh), -20) % 0x100000000
    layered = "LAYERED" if (ex >> 19) % 2 else "no-layered"
    topmost = "TOPMOST" if (ex >> 3) % 2 else ""
    print("exstyle:", hex(ex), layered, topmost)
    walk = u.GetWindow(wintypes.HWND(ph), 2)
    above = False
    seen = set()
    while walk and int(walk) not in seen:
        seen.add(int(walk))
        if int(walk) == bh:
            above = True
            break
        walk = u.GetWindow(wintypes.HWND(int(walk)), 2)
    print("button is above paint in z:", above)
p.terminate()
