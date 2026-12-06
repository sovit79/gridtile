r"""Final store shots (v6): only demo windows tile; buttons composited.

The tiler sees every tilable window, so right before the press all non-demo
windows intersecting the primary frame are minimised (restored at the end,
positions untouched). Demo windows (mspaint) are then the only tile set ->
exact 2x2 / 1x2. Caption buttons are composited with the app's own
draw_caption_button at caption_slot positions so the frame always shows
what the user sees (GDI captures miss layered windows mid-raise).

    python scripts\store_shot6.py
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
DEMO_PROCESSES = ("mspaint.exe",)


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


PARKED = []


def park_others(wa):
    """Minimise every tilable non-demo window touching the primary frame."""
    n = 0
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if (win.process_name or "").lower() in DEMO_PROCESSES:
            continue
        l, t, r, b = win.rect
        if r <= wa[0] + 4 or l >= wa[2] - 4 or b <= wa[1] + 4 or t >= wa[3]:
            continue
        user32.ShowWindow(wintypes.HWND(win.hwnd), 6)
        PARKED.append(win.hwnd)
        n += 1
    return n


def snapshot_crop(wa, tag: str) -> None:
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
    im = ImageGrab.grabclipboard() or ImageGrab.grab(all_screens=True)
    im = im.convert("RGBA")
    ox = user32.GetSystemMetrics(76)
    oy = user32.GetSystemMetrics(77)
    shot = im.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
    if shot.size != (1920, 1080):
        shot = shot.resize((1920, 1080))
    out = os.path.join(ROOT, "assets", "store", tag)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shot.convert("RGB").save(out)


def stamp_buttons(wa, tag: str) -> int:
    from PIL import Image
    from gridtile.overlay import CaptionTheme, caption_slot, draw_caption_button
    out = os.path.join(ROOT, "assets", "store", tag)
    im = Image.open(out).convert("RGBA")
    n = 0
    for win in w.list_windows(include_minimized=False):
        if (win.process_name or "").lower() not in DEMO_PROCESSES:
            continue
        rect = win.bounds or win.rect
        if not rect:
            continue
        if rect[2] <= wa[0] or rect[0] >= wa[2] or rect[3] <= wa[1]:
            continue
        x, y, bw, bh = caption_slot(rect, 1.0, CaptionTheme())
        glyph = draw_caption_button(bw, bh, "idle", False, 1.0,
                                    CaptionTheme())
        pos = (rect[0] - wa[0] + (x - rect[0]), rect[1] - wa[1] + (y - rect[1]))
        im.paste(glyph, pos, glyph)
        n += 1
    im.convert("RGB").save(out)
    return n


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    cfg = load_settings().normalized()
    cfg.animate = False
    cfg.show_preview = False
    cfg.include_minimized = False
    cfg.monitor_scope = "current"
    cfg.gap = 0
    cfg.margin = 0
    cfg.window_buttons = True
    save_settings(cfg)

    for p in psutil.process_iter(["name", "pid", "cmdline"]):
        try:
            nm = (p.info["name"] or "").lower()
            cl = p.info["cmdline"] or []
            if nm == "gridtile.exe" or (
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

    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
    time.sleep(9.0)
    parked = park_others(wa)
    print(f"parked {parked} non-demo windows")
    time.sleep(0.8)

    btns = live_buttons()
    target = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 200:
            target = h
            break
    print(f"live buttons: {len(btns)}; target {target}")
    if not target:
        print("FAIL: no caption button")
        return 1

    clicktest.click(target)              # 2x2
    time.sleep(1.6)
    snapshot_crop(wa, "shot-2x2.png")
    n = stamp_buttons(wa, "shot-2x2.png")
    print(f"shot-2x2: {n} buttons stamped")
    clicktest.double(target)
    time.sleep(1.6)

    for p in procs[2:]:
        p.terminate()
    time.sleep(2.0)
    park_others(wa)
    btns = live_buttons()
    target = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 200:
            target = h
            break
    if target:
        clicktest.click(target)          # 1x2 side by side
        time.sleep(1.6)
        snapshot_crop(wa, "shot-2up.png")
        n = stamp_buttons(wa, "shot-2up.png")
        print(f"shot-2up: {n} buttons stamped")
        clicktest.double(target)
        time.sleep(1.4)
    for p in procs[:2]:
        p.terminate()
    time.sleep(1.2)

    # restore exactly the windows this run minimised (never user-minimised
    # ones): SW_RESTORE puts each back with its own previous position
    restored = 0
    for h in PARKED:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.ShowWindow(wintypes.HWND(h), 9)
            restored += 1
    print(f"restored {restored} user window(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
