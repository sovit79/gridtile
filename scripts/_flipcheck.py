import sys, time, ctypes, subprocess, os
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile\scripts")
from ctypes import wintypes
from gridtile import winutil as w
import clicktest, psutil

u = ctypes.windll.user32
gdi = ctypes.windll.gdi32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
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


if not wins("MSPaintApp"):
    subprocess.Popen(["mspaint.exe"])
    time.sleep(7)
b = wins("GridTileWinButton")
r = {h: w.get_window_rect(h) for h in b}
t2 = [h for h, v in r.items() if v and v[1] > 100 and v[2] < 1920]
h0 = t2[0]
print("button", h0, r[h0])
ex = u.GetWindowLongW(wintypes.HWND(h0), -20) % 0x100000000
print("exstyle:", hex(ex))
u.SetWindowPos(wintypes.HWND(h0), ctypes.c_void_p(-1), 0, 0, 0, 0,
               0x0001 | 0x0002)
time.sleep(0.15)
ex2 = u.GetWindowLongW(wintypes.HWND(h0), -20) % 0x100000000
vis = bool(u.IsWindowVisible(h0))
print("after flip exstyle:", hex(ex2), "topmost bit:", bool(ex2 & 8), "vis:", vis)
from PIL import ImageGrab
rr = w.get_window_rect(h0)
ox = u.GetSystemMetrics(76)
oy = u.GetSystemMetrics(77)
im = ImageGrab.grab(all_screens=True)
crop = im.crop((rr[0] - ox - 4, rr[1] - oy, rr[2] - ox + 4, rr[3] - oy))
px = crop.load()
dark = sum(1 for y in range(crop.height) for x in range(crop.width)
           if sum(px[x, y]) < 150)
print("screen-bitblt crop", crop.size, "dark:", dark)
wDC = u.GetWindowDC(ctypes.c_void_p(h0))
mDC = gdi.CreateCompatibleDC(wDC)
bmp = gdi.CreateCompatibleBitmap(wDC, rr[2] - rr[0], rr[3] - rr[1])
gdi.SelectObject(mDC, bmp)
u.PrintWindow(ctypes.c_void_p(h0), mDC, 2)


class BI(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("bmiX", ctypes.c_long),
                ("bmiY", ctypes.c_long), ("bmiC", ctypes.c_long),
                ("bmiM", ctypes.c_long)]


info = BI()
info.biSize = 40
info.biWidth = rr[2] - rr[0]
info.biHeight = -(rr[3] - rr[1])
info.biPlanes = 1
info.biBitCount = 32
buf = ctypes.create_string_buffer((rr[2] - rr[0]) * (rr[3] - rr[1]) * 4)
gdi.GetDIBits(mDC, bmp, 0, rr[3] - rr[1], buf, ctypes.byref(info), 0)
d = buf.raw
nglyph = sum(1 for i in range(0, len(d), 4)
             if d[i] < 80 and d[i + 1] < 80 and d[i + 2] < 90)
print("PrintWindow glyph px:", nglyph)
