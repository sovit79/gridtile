r"""Final store screenshots: deterministic config, DWM snapshot capture.

The GDI BitBlt path misses layered caption buttons; VK_SNAPSHOT grabs the
DWM-composited image where the buttons are present (verified).

    python scripts\store_shot4.py
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from ctypes import wintypes  # noqa: E402

from gridtile import winutil as w  # noqa: E402
from gridtile.config import load_settings, save_settings  # noqa: E402
import clicktest  # noqa: E402
import psutil  # noqa: E402

user32 = ctypes.windll.user32


def live_buttons():
    out = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND,
                                  wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "GridTileWinButton" and user32.IsWindowVisible(h):
            out.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def snapshot_crop(wa, tag: str) -> None:
    """DWM-composited full-desktop grab, cropped to the work area."""
    from PIL import ImageGrab
    for _ in range(2):
        user32.keybd_event(0x1B, 0, 0, 0)
        user32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(0.12)
    user32.keybd_event(0x5B, 0, 0, 0)
    user32.keybd_event(0x2C, 0, 0, 0)
    user32.keybd_event(0x2C, 0, 2, 0)
    user32.keybd_event(0x5B, 0, 2, 0)
    time.sleep(1.3)
    im = ImageGrab.grabclipboard()
    if im is None:
        im = ImageGrab.grab(all_screens=True)
    im = im.convert("RGB")
    ox = user32.GetSystemMetrics(76)
    oy = user32.GetSystemMetrics(77)
    shot = im.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
    if shot.size != (1920, 1080):
        shot = shot.resize((1920, 1080))
    out = os.path.join(ROOT, "assets", "store", tag)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shot.save(out)
    print("saved", out)


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    cfg = load_settings().normalized()
    cfg.animate = False
    cfg.show_preview = False
    cfg.include_minimized = True
    cfg.monitor_scope = "current"
    cfg.gap = 0
    cfg.margin = 0
    cfg.window_buttons = True
    save_settings(cfg)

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
    subprocess.Popen([os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
    time.sleep(5.0)

    monitors = w.list_monitors()
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    wa = (primary.work_left, primary.work_top,
          primary.work_right, primary.work_bottom)

    # minimise every other user window on this monitor for a clean frame
    parked = []
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if win.rect[2] <= wa[0] or win.rect[0] >= wa[2] or win.rect[3] <= wa[1]:
            continue
        parked.append((win.hwnd, win.rect))
        user32.ShowWindow(wintypes.HWND(win.hwnd), 6)
    time.sleep(0.7)

    # 2x2: four paint windows
    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
    time.sleep(8.5)
    btns = live_buttons()
    print("caption buttons live:", len(btns))
    if not btns:
        print("FAIL: no caption buttons")
        return 1
    # click a button whose slot sits on the primary work area
    target = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 100:
            target = h
            break
    if not target:
        target = btns[0]
    clicktest.click(target)
    time.sleep(1.2)
    snapshot_crop(wa, "shot-2x2.png")
    clicktest.double(target)
    time.sleep(1.2)

    # side-by-side: two paint windows
    for p in procs[2:]:
        p.terminate()
    time.sleep(1.6)
    btns = live_buttons()
    target = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 100:
            target = h
            break
    if target:
        clicktest.click(target)
        time.sleep(1.2)
        snapshot_crop(wa, "shot-2up.png")
        clicktest.double(target)
        time.sleep(1.0)
    for p in procs[:2]:
        p.terminate()
    time.sleep(1.0)

    # restore the user's windows
    for h, rect in parked:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.ShowWindow(wintypes.HWND(h), 9)
            user32.SetWindowPos(wintypes.HWND(h), None, rect[0], rect[1],
                                rect[2] - rect[0], rect[3] - rect[1],
                                0x0040 | 0x0010)
    print(f"restored {len(parked)} user window(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
