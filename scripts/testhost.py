r"""Throwaway window host used by scripts\\selfcheck.py.

Creates N ordinary top-level windows and pumps them until killed. It has to be a
separate process: GridTile deliberately refuses to tile windows belonging to its
own process, so a check that made its windows in-process would see them filtered.

    python scripts\\testhost.py [count]

Prints READY once the windows exist, then stays alive.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

CLASS_NAME = "GridTileSelfCheckWindow"
WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_VISIBLE = 0x10000000
COLOR_WINDOW_PLUS_ONE = 3

user32 = ctypes.WinDLL("user32", use_last_error=True)
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
                            wintypes.WPARAM, wintypes.LPARAM)
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
    wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT,
                                 wintypes.WPARAM, wintypes.LPARAM]
user32.RegisterClassExW.argtypes = [ctypes.c_void_p]
user32.RegisterClassExW.restype = wintypes.USHORT
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                               wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int

_PROC = WNDPROC(lambda hwnd, msg, wp, lp: user32.DefWindowProcW(hwnd, msg, wp, lp))


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT), ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HANDLE), ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HANDLE),
    ]


def main() -> int:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    origin_x = int(sys.argv[2]) if len(sys.argv) > 2 else 80
    origin_y = int(sys.argv[3]) if len(sys.argv) > 3 else 80
    # Match the tiler's coordinate space, otherwise a DPI-aware caller sees the
    # cascade in the wrong place on a scaled display.
    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

    instance = ctypes.windll.kernel32.GetModuleHandleW(None)
    info = WNDCLASSEXW()
    info.cbSize = ctypes.sizeof(info)
    info.lpfnWndProc = _PROC
    info.hInstance = instance
    info.hbrBackground = COLOR_WINDOW_PLUS_ONE
    info.lpszClassName = CLASS_NAME
    if not user32.RegisterClassExW(ctypes.byref(info)):
        if ctypes.get_last_error() != 1410:  # ERROR_CLASS_ALREADY_EXISTS
            print(f"FAIL RegisterClassExW {ctypes.get_last_error()}", flush=True)
            return 1

    handles = []
    for i in range(count):
        hwnd = user32.CreateWindowExW(
            0, CLASS_NAME, f"GridTile selfcheck {i + 1}/{count}",
            WS_OVERLAPPEDWINDOW | WS_VISIBLE,
            origin_x + i * 60, origin_y + i * 40, 640, 420,
            None, None, instance, None,
        )
        if not hwnd:
            print(f"FAIL CreateWindowExW {ctypes.get_last_error()}", flush=True)
            return 1
        handles.append(int(ctypes.cast(hwnd, ctypes.c_void_p).value))

    print(f"READY {len(handles)} {handles}", flush=True)

    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(message))
        user32.DispatchMessageW(ctypes.byref(message))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
