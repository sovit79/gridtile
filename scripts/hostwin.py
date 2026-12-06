r"""One plain movable window per process: python hostwin.py X Y W H [TITLE]."""
import ctypes
import sys
from ctypes import wintypes

u = ctypes.windll.user32
k = ctypes.windll.kernel32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
u.DefWindowProcW.restype = ctypes.c_ssize_t
u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT,
                             ctypes.c_size_t, ctypes.c_ssize_t]
x, y, wid, hei = (int(v) for v in sys.argv[1:5])
title = sys.argv[5] if len(sys.argv) > 5 else "HostWin"

WNDPROC = ctypes.WINFUNCTYPE(wintypes.LPARAM, wintypes.HWND, wintypes.UINT,
                             wintypes.WPARAM, wintypes.LPARAM)


def proc(h, m, wp, lp):
    if m == 0x0002:  # WM_DESTROY
        u.PostQuitMessage(0)
        return 0
    return u.DefWindowProcW(h, m, wp, lp)


hinstance = k.GetModuleHandleW(None)
wc = wintypes.WNDCLASSW() if hasattr(wintypes, "WNDCLASSW") else None


class WC(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE),
                ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE),
                ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR)]


gdi = ctypes.windll.gdi32
cursor = u.LoadCursorW(0, wintypes.LPCWSTR(32512))
brush = gdi.GetStockObject(0)
wc = WC(0, WNDPROC(proc), 0, 0, hinstance, 0,
        cursor, brush, None, "HostWinCls")
atom = u.RegisterClassW(ctypes.byref(wc))
hwnd = u.CreateWindowExW(0, "HostWinCls", title, 0x00CF0000,  # WS_OVERLAPPEDWINDOW
                         x, y, wid, hei, 0, 0, hinstance, None)
u.ShowWindow(hwnd, 5)  # SW_SHOW
u.UpdateWindow(hwnd)
print(hex(hwnd), flush=True)
msg = wintypes.MSG()
while u.GetMessageW(ctypes.byref(msg), 0, 0, 0) > 0:
    u.TranslateMessage(ctypes.byref(msg))
    u.DispatchMessageW(ctypes.byref(msg))
