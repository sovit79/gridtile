r"""Store shot v3 — drives the real caption buttons like a user would.

Only the demo paint windows are tileable during the shoot: user windows are
parked off-monitor AND minimised, config include_minimized is forced False
for the session, preview toast is off. Captures 2x2 and side-by-side at
1920x1080, then restores everything.
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from ctypes import wintypes  # noqa: E402

from gridtile import winutil as w  # noqa: E402
import clicktest  # noqa: E402
import psutil  # noqa: E402

user32 = ctypes.windll.user32
LOG = os.path.expandvars(r"%APPDATA%\GridTile\gridtile.log")


def caption_buttons(visible_only=True) -> list[int]:
    out = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "GridTileWinButton":
            if not visible_only or user32.IsWindowVisible(h):
                out.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def topmost_caption_buttons(on):
    """GDI screen captures skip DWM-composited non-topmost layered windows;
    flip buttons topmost for the single frame we photograph, then restore."""
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    HWND_TOPMOST = ctypes.c_void_p(-1)
    HWND_NOTOPMOST = ctypes.c_void_p(-2)
    rects = []

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "GridTileWinButton":
            rects.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    insert = HWND_TOPMOST if on else HWND_NOTOPMOST
    for h in rects:
        user32.SetWindowPos(wintypes.HWND(h), insert, 0, 0, 0, 0,
                            0x0001 | 0x0002 | 0x0010)
    return len(rects)


audit: dict = {}


def grab(wa, tag: str) -> None:
    from PIL import ImageGrab
    time.sleep(1.9)                      # let any toast expire
    n = topmost_caption_buttons(True)
    time.sleep(0.10)
    for _ in range(2):                   # close stray tooltips/flyouts
        user32.keybd_event(0x1B, 0, 0, 0)
        user32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(0.12)
    ox = user32.GetSystemMetrics(76)
    oy = user32.GetSystemMetrics(77)
    full = ImageGrab.grab(all_screens=True)
    shot = full.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
    topmost_caption_buttons(False)
    if shot.size != (1920, 1080):
        shot = shot.resize((1920, 1080))
    out = os.path.join(ROOT, "assets", "store", tag)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shot.save(out)
    print("saved", out)


def main() -> int:
    w.enable_dpi_awareness()
    # kill leftover demos
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if (p.info["name"] or "").lower() in ("mspaint.exe", "notepad.exe"):
                p.kill()
        except Exception:
            pass

    # session config: no minis as tile targets, no preview toast, tight grid
    cfgp = os.path.expandvars(r"%APPDATA%\GridTile\config.json")
    cfg = json.load(open(cfgp, encoding="utf-8"))
    cfg.update({"include_minimized": False, "show_preview": False,
                "gap": 0, "margin": 0, "monitor_scope": "all"})
    json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=2)
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if (p.info["name"] or "").lower() == "gridtile.exe":
                p.kill()
        except Exception:
            pass
    time.sleep(1.1)
    subprocess.Popen([os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
    time.sleep(5.5)

    monitors = w.list_monitors()
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    wa = (primary.work_left, primary.work_top,
          primary.work_right, primary.work_bottom)

    # park + minimise user windows (minimised = skipped by include_minimized=False)
    parked = []
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if win.rect[2] <= wa[0] or win.rect[0] >= wa[2] or win.rect[3] <= wa[1]:
            continue
        parked.append((win.hwnd, win.rect))
        user32.ShowWindow(wintypes.HWND(win.hwnd), 6)     # SW_MINIMIZE
    print(f"parked+minimised {len(parked)} user window(s)")
    time.sleep(0.6)

    # 2x2 shot: four paint windows, caption button click
    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
    time.sleep(8.0)
    caps = caption_buttons()
    print("caption buttons:", len(caps))
    if not caps:
        print("FAIL: no caption buttons")
        return 1
    clicktest.click(caps[0])
    time.sleep(0.8)
    grab(wa, "shot-2x2.png")

    # double-click restores
    clicktest.double(caps[0])
    time.sleep(1.4)

    # side-by-side shot: two paint windows only
    for p in procs[2:]:
        p.terminate()
    time.sleep(1.4)
    caps = caption_buttons()
    if caps:
        clicktest.click(caps[0])
        time.sleep(0.8)
        grab(wa, "shot-2up.png")
        clicktest.double(caps[0])
        time.sleep(1.0)
    for p in procs[:2]:
        p.terminate()
    time.sleep(1.2)

    # restore user windows to their remembered spots
    for h, rect in parked:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.ShowWindow(wintypes.HWND(h), 9)        # SW_RESTORE
            user32.SetWindowPos(wintypes.HWND(h), None, rect[0], rect[1],
                                rect[2] - rect[0], rect[3] - rect[1],
                                0x0040 | 0x0010)
    print(f"restored {len(parked)}")
    from PIL import Image
    for tag, rects in audit.items():
        im = Image.open(os.path.join(ROOT, "assets", "store", tag)).convert("RGB")
        px = im.load()
        ox = user32.GetSystemMetrics(76)
        oy = user32.GetSystemMetrics(77)
        res = []
        for (l, t, r, b) in rects:
            x0, y0 = l - wa[0] + (wa[0] - ox) - ox * 0, t  # crop was (wa-ox)
            cx0 = l - ox - (wa[0] - ox)
            cy0 = t - oy - (wa[1] - oy)
            dark = sum(1 for yy in range(max(0, cy0), min(im.height, cy0 + b - t))
                       for xx in range(max(0, cx0), min(im.width, cx0 + r - l))
                       if sum(px[xx, yy]) < 150)
            res.append((l, t, dark))
        print(tag, "button glyph px:", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
