r"""Clean monitor grid shot for the Microsoft Store listing.

Moves everything off the primary work area, opens three notepad windows with
sample content, tiles them with the real button, screenshots the monitor,
then closes the notepads and restores the original window positions.

    python scripts\store_shot.py
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ctypes import wintypes  # noqa: E402

from gridtile import winutil as w  # noqa: E402

user32 = ctypes.windll.user32

def _noop():
    pass


SAMPLES = [
    "Project plan\n\n- ship v1.3 to the Microsoft Store\n- one click: windows "
    "snap into a clean grid\n- click again: horizontal / vertical flip",
    "Meeting notes\n\nGrid layout demo\n  left  - editor\n  top   - browser\n"
    "  right - notes\nEverything on demand, nothing permanent.",
    "README.txt\n\nGridTile tiles the windows on your monitor with one click "
    "and puts them exactly back with another.",
]


def _find_button() -> int:
    found = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "GridTileButton":
            found.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return found[0] if found else 0


def send(hwnd: int, text: str) -> None:
    buf = ctypes.create_unicode_buffer(text)
    edit = user32.FindWindowExW(wintypes.HWND(hwnd), None, "Edit", None)
    target = edit or wintypes.HWND(hwnd)
    user32.SendMessageW(target, 0x000C, 0, buf)  # WM_SETTEXT


def main() -> int:
    import clicktest

    w.enable_dpi_awareness()
    monitors = w.list_monitors()
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    wa = (primary.work_left, primary.work_top,
          primary.work_right, primary.work_bottom)

    parked = []
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if win.rect[2] <= wa[0] or win.rect[0] >= wa[2] or win.rect[3] <= wa[1]:
            continue
        parked.append((win.hwnd, win.rect))
        user32.SetWindowPos(wintypes.HWND(win.hwnd), None, wa[2] + 60,
                            win.rect[1], win.rect[2] - win.rect[0],
                            win.rect[3] - win.rect[1], 0x0040 | 0x0010)
    print(f"parked {len(parked)} window(s)")
    time.sleep(0.5)

    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(3)]
    time.sleep(7.0)
    pads = [x.hwnd for x in w.list_windows(include_minimized=False)
            if any(x.process_id == p.pid for p in procs)]
    print("paint windows:", len(pads))

    btn = _find_button()
    if not btn:
        print("FAIL: no GridTileButton window")
        return 1

    def grab(tag: str) -> None:
        from PIL import ImageGrab
        ox = user32.GetSystemMetrics(76)
        oy = user32.GetSystemMetrics(77)
        full = ImageGrab.grab(all_screens=True)
        shot = full.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
        if shot.size != (1920, 1080):
            shot = shot.resize((1920, 1080))
        out = os.path.join(ROOT, "assets", "store", tag)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shot.save(out)
        print("saved", out)

    clicktest.click(btn)           # tile -> 1x3H
    time.sleep(1.6)
    grab("shot-grid.png")
    clicktest.double(btn)          # restore
    time.sleep(1.4)

    p4 = subprocess.Popen(["mspaint.exe"])
    time.sleep(6.0)
    pads.append([x.hwnd for x in w.list_windows(include_minimized=False)
                 if x.process_id == p4.pid][0])
    clicktest.click(btn)           # tile 2x2
    time.sleep(1.6)
    grab("shot-grid-2x2.png")
    clicktest.double(btn)
    time.sleep(1.2)

    for p in procs + [p4]:
        try:
            p.terminate()
        except Exception:
            pass
    time.sleep(1.2)
    for h, rect in parked:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.SetWindowPos(wintypes.HWND(h), None, rect[0], rect[1],
                                rect[2] - rect[0], rect[3] - rect[1],
                                0x0040 | 0x0010)
    print(f"restored {len(parked)} window(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
